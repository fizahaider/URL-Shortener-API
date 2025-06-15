# 🔗 URL Shortener API

A beginner-friendly **REST API** built with **FastAPI**, **SQLite**, and **Pydantic** that:

- ✂️ Shortens long URLs into compact codes
- 📊 Tracks click counts per short link
- 🔖 Supports custom aliases
- 🗄️ Persists all data in a local SQLite database
- 📄 Auto-generates interactive docs at `/docs`

---

## 📁 Project Structure

```
URL_Shortner/
├── main.py          ← FastAPI app + all routes
├── database.py      ← SQLite connection & table setup
├── models.py        ← Pydantic request/response models
├── shortener.py     ← Short code generation (base62)
├── requirements.txt ← Python dependencies
└── urls.db          ← SQLite DB (auto-created on first run)
```

---

## 🚀 Getting Started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the server

```bash
uvicorn main:app --reload
```

The API will be live at **http://127.0.0.1:8000**

### 3. Explore the docs

Open **http://127.0.0.1:8000/docs** in your browser for the interactive Swagger UI.

---

## 📡 API Endpoints

| Method   | Endpoint               | Description                             |
|----------|------------------------|-----------------------------------------|
| `GET`    | `/health`              | Check API is running                    |
| `POST`   | `/shorten`             | Create a shortened URL                  |
| `GET`    | `/{short_code}`        | Redirect to original URL (tracks click) |
| `GET`    | `/stats/{short_code}`  | View stats (no click increment)         |
| `GET`    | `/urls/all`            | List all shortened URLs (paginated)     |
| `DELETE` | `/urls/{short_code}`   | Delete a URL mapping                    |

---

## 🧪 Example Usage

### Shorten a URL

```bash
curl -X POST http://127.0.0.1:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"original_url": "https://www.google.com/search?q=fastapi+tutorial"}'
```

**Response:**
```json
{
  "id": 1,
  "short_code": "aB3k9Xz",
  "original_url": "https://www.google.com/search?q=fastapi+tutorial",
  "short_url": "http://127.0.0.1:8000/aB3k9Xz",
  "click_count": 0,
  "created_at": "2024-01-01 12:00:00"
}
```

### Shorten with a custom alias

```bash
curl -X POST http://127.0.0.1:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"original_url": "https://fastapi.tiangolo.com", "custom_alias": "fastapi"}'
```

### Get click stats

```bash
curl http://127.0.0.1:8000/stats/fastapi
```

### Redirect (triggers click count++)

```bash
curl -L http://127.0.0.1:8000/fastapi
```

### List all URLs

```bash
curl "http://127.0.0.1:8000/urls/all?limit=10&offset=0"
```

### Delete a URL

```bash
curl -X DELETE http://127.0.0.1:8000/urls/fastapi
```

---

## 🧠 Key Concepts Covered

| Concept | Where |
|---|---|
| **FastAPI routing** | `main.py` — `@app.get`, `@app.post`, `@app.delete` |
| **Pydantic validation** | `models.py` — `URLCreateRequest` with `@field_validator` |
| **SQLite DB ops** | `database.py` — raw SQL with `sqlite3` stdlib |
| **Redirect response** | `main.py` — `RedirectResponse` with 302 status |
| **HTTP status codes** | 201 Created, 409 Conflict, 404 Not Found |
| **Context managers** | `database.py` — `@contextmanager get_db()` |
| **Pagination** | `/urls/all` — `limit` and `offset` query params |
