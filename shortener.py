"""
URL shortening logic — generates unique short codes.
Uses base62 encoding for compact, URL-safe short codes.
"""
import random
import string
import sqlite3

# Alphabet for base62 encoding: 0-9, a-z, A-Z
BASE62_ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase
SHORT_CODE_LENGTH = 7


def generate_short_code(length: int = SHORT_CODE_LENGTH) -> str:
    """
    Generate a random base62 short code of the given length.
    Example output: 'aB3k9Xz'
    """
    return "".join(random.choices(BASE62_ALPHABET, k=length))


def create_unique_short_code(conn: sqlite3.Connection, max_attempts: int = 10) -> str:
    """
    Generate a short code guaranteed to be unique in the database.
    Retries up to `max_attempts` times before raising an error.
    """
    for _ in range(max_attempts):
        code = generate_short_code()
        row = conn.execute(
            "SELECT id FROM urls WHERE short_code = ?", (code,)
        ).fetchone()
        if row is None:
            return code  # Code is unique, return it

    raise RuntimeError(
        f"Failed to generate a unique short code after {max_attempts} attempts. "
        "The database may be nearly full."
    )


def is_alias_available(conn: sqlite3.Connection, alias: str) -> bool:
    """Check whether a custom alias is not already taken."""
    row = conn.execute(
        "SELECT id FROM urls WHERE short_code = ?", (alias,)
    ).fetchone()
    return row is None
