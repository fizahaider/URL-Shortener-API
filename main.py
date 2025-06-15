"""
URL Shortener REST API — built with FastAPI + SQLite + Pydantic.

Endpoints:
  POST   /shorten          → Create a shortened URL
  GET    /{short_code}     → Redirect to original URL (tracks click)
  GET    /stats/{short_code} → Get stats for a short URL (no click tracking)
  GET    /urls/all         → List all shortened URLs
  DELETE /urls/{short_code} → Delete a URL mapping
  GET    /health           → Health check
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone

from database import init_db, get_db
from models import URLCreateRequest, URLResponse, URLStats, HealthResponse
from shortener import create_unique_short_code, is_alias_available

# ---------------------------------------------------------------------------
# App Initialization
# ---------------------------------------------------------------------------

app = FastAPI(
    title="🔗 URL Shortener API",
    description=(
        "A clean REST API that shortens URLs, tracks click counts, "
        "and stores all data in SQLite. Built with FastAPI + Pydantic."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow all origins for development (tighten in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Initialize the SQLite database on server start."""
    init_db()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def build_short_url(request: Request, short_code: str) -> str:
    """Construct the full short URL from the request's base URL."""
    base = str(request.base_url).rstrip("/")
    return f"{base}/{short_code}"


def row_to_url_response(row, short_url: str) -> dict:
    return {
        "id": row["id"],
        "short_code": row["short_code"],
        "original_url": row["original_url"],
        "short_url": short_url,
        "click_count": row["click_count"],
        "created_at": row["created_at"],
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["Meta"])
def health_check():
    """Check that the API is running."""
    return HealthResponse(
        status="ok",
        message="URL Shortener API is up and running!",
        version="1.0.0",
    )


@app.post(
    "/shorten",
    response_model=URLResponse,
    status_code=201,
    tags=["URL Shortener"],
    summary="Create a shortened URL",
)
def shorten_url(payload: URLCreateRequest, request: Request):
    """
    Accept a long URL and return a shortened version.

    - Optionally provide a **custom_alias** (3–20 alphanumeric chars).
    - If no alias is given, a random 7-char base62 code is generated.
    """
    with get_db() as conn:
        # Determine the short code to use
        if payload.custom_alias:
            if not is_alias_available(conn, payload.custom_alias):
                raise HTTPException(
                    status_code=409,
                    detail=f"The alias '{payload.custom_alias}' is already taken. Choose another.",
                )
            short_code = payload.custom_alias
        else:
            short_code = create_unique_short_code(conn)

        # Insert the new URL mapping
        cursor = conn.execute(
            """
            INSERT INTO urls (short_code, original_url, created_at)
            VALUES (?, ?, datetime('now'))
            """,
            (short_code, payload.original_url),
        )
        row_id = cursor.lastrowid

        # Fetch the newly created row
        row = conn.execute(
            "SELECT * FROM urls WHERE id = ?", (row_id,)
        ).fetchone()

    short_url = build_short_url(request, short_code)
    return row_to_url_response(row, short_url)


@app.get(
    "/urls/all",
    response_model=list[URLResponse],
    tags=["URL Shortener"],
    summary="List all shortened URLs",
)
def list_all_urls(request: Request, limit: int = 50, offset: int = 0):
    """
    Return a paginated list of all shortened URL records.

    - **limit**: max records to return (default 50)
    - **offset**: number of records to skip (for pagination)
    """
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM urls ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()

    return [
        row_to_url_response(row, build_short_url(request, row["short_code"]))
        for row in rows
    ]


@app.get(
    "/stats/{short_code}",
    response_model=URLStats,
    tags=["URL Shortener"],
    summary="Get statistics for a short URL",
)
def get_url_stats(short_code: str, request: Request):
    """
    Return click count and metadata for a given short code.
    This endpoint does **not** increment the click count.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM urls WHERE short_code = ?", (short_code,)
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail=f"Short code '{short_code}' not found.")

    short_url = build_short_url(request, short_code)
    return {
        "id": row["id"],
        "short_code": row["short_code"],
        "original_url": row["original_url"],
        "short_url": short_url,
        "click_count": row["click_count"],
        "created_at": row["created_at"],
        "last_accessed": row["last_accessed"],
    }


@app.delete(
    "/urls/{short_code}",
    status_code=200,
    tags=["URL Shortener"],
    summary="Delete a shortened URL",
)
def delete_url(short_code: str):
    """
    Permanently delete a shortened URL mapping by its short code.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM urls WHERE short_code = ?", (short_code,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Short code '{short_code}' not found.",
            )

        conn.execute("DELETE FROM urls WHERE short_code = ?", (short_code,))

    return {"message": f"Short URL '{short_code}' has been deleted successfully."}


# ---------------------------------------------------------------------------
# Redirect route — MUST be last to avoid shadowing other routes
# ---------------------------------------------------------------------------

@app.get(
    "/{short_code}",
    tags=["URL Shortener"],
    summary="Redirect to original URL",
    response_class=RedirectResponse,
)
def redirect_to_url(short_code: str, request: Request):
    """
    Redirect the client to the original URL associated with the short code.
    Increments the click counter and updates `last_accessed` timestamp.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM urls WHERE short_code = ?", (short_code,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Short code '{short_code}' does not exist.",
            )

        # Increment click count and update last_accessed
        conn.execute(
            """
            UPDATE urls
            SET click_count  = click_count + 1,
                last_accessed = datetime('now')
            WHERE short_code = ?
            """,
            (short_code,),
        )

    return RedirectResponse(url=row["original_url"], status_code=302)
