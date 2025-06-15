"""
Database setup and connection management using SQLite.
All DB operations use the sqlite3 standard library — no ORM required.
"""
import sqlite3
import os
from contextlib import contextmanager

# Path to the SQLite database file
DB_PATH = os.path.join(os.path.dirname(__file__), "urls.db")


def get_connection() -> sqlite3.Connection:
    """Create and return a new SQLite connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Allows dict-like column access
    conn.execute("PRAGMA journal_mode=WAL")  # Better concurrency
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    """Context manager that yields a DB connection and auto-commits/rolls back."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """
    Create the 'urls' table if it does not already exist.
    Called once at application startup.
    """
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS urls (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        short_code   TEXT    NOT NULL UNIQUE,
        original_url TEXT    NOT NULL,
        click_count  INTEGER NOT NULL DEFAULT 0,
        created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
        last_accessed TEXT
    );
    """
    with get_db() as conn:
        conn.execute(create_table_sql)
    print(f"[DB] Database initialized at: {DB_PATH}")
