"""Task 1 - Fetch books from a REST API, store them in SQLite, and display them.

Default source: the public Open Library search API (no key needed).
Any API that returns a JSON list of {title, author, publication_year} also works,
so the script can be pointed at the bundled mock API for offline runs.

Usage:
    python src/books_to_sqlite.py                       # Open Library, query "python"
    python src/books_to_sqlite.py --query "clean code"
    python src/books_to_sqlite.py --url http://127.0.0.1:8000/books
"""
from __future__ import annotations

import argparse
import sqlite3
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from http_client import ApiError, get_json

OPEN_LIBRARY_URL = "https://openlibrary.org/search.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id      TEXT    NOT NULL UNIQUE,      -- stable id from the API, used for upserts
    title            TEXT    NOT NULL,
    author           TEXT    NOT NULL DEFAULT 'Unknown',
    publication_year INTEGER CHECK (publication_year IS NULL OR publication_year BETWEEN 0 AND 2100),
    fetched_at       TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);
CREATE INDEX IF NOT EXISTS idx_books_year   ON books(publication_year);
"""


@dataclass(frozen=True)
class Book:
    external_id: str
    title: str
    author: str
    publication_year: int | None


def open_library_url(query: str, limit: int) -> str:
    params = {"q": query, "limit": limit, "fields": "key,title,author_name,first_publish_year"}
    return f"{OPEN_LIBRARY_URL}?{urllib.parse.urlencode(params)}"


def _to_year(value: Any) -> int | None:
    try:
        year = int(value)
    except (TypeError, ValueError):
        return None
    return year if 0 <= year <= 2100 else None


def normalize(payload: Any) -> list[Book]:
    """Accept either Open Library's {"docs": [...]} shape or a plain list of book objects."""
    records = payload.get("docs", []) if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("Expected a list of books or an object with a 'docs' list")

    books: list[Book] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        title = str(rec.get("title") or "").strip()
        if not title:
            continue  # a book without a title is not useful; skip it
        author = rec.get("author")
        if author is None and rec.get("author_name"):
            author = ", ".join(rec["author_name"][:3])
        year = _to_year(rec.get("publication_year", rec.get("first_publish_year")))
        external_id = str(rec.get("key") or rec.get("id") or f"{title}|{author}|{year}").strip()
        books.append(Book(external_id, title, str(author or "Unknown").strip(), year))
    return books


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def save_books(conn: sqlite3.Connection, books: Iterable[Book]) -> int:
    """Upsert books in one transaction; re-running the script never creates duplicates."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [(b.external_id, b.title, b.author, b.publication_year, now) for b in books]
    with conn:  # commits on success, rolls back on error
        conn.executemany(
            """
            INSERT INTO books (external_id, title, author, publication_year, fetched_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(external_id) DO UPDATE SET
                title = excluded.title,
                author = excluded.author,
                publication_year = excluded.publication_year,
                fetched_at = excluded.fetched_at
            """,
            rows,
        )
    return len(rows)


def load_books(conn: sqlite3.Connection, limit: int = 50) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT title, author, publication_year FROM books "
        "ORDER BY publication_year IS NULL, publication_year, title LIMIT ?",
        (limit,),
    ).fetchall()


def render_table(rows: list[sqlite3.Row]) -> str:
    headers = ("Title", "Author", "Year")
    data = [(r["title"][:45], r["author"][:28], str(r["publication_year"] or "-")) for r in rows]
    widths = [max(len(h), *(len(row[i]) for row in data)) if data else len(h) for i, h in enumerate(headers)]
    line = "-+-".join("-" * w for w in widths)
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    out = [fmt.format(*headers), line, *(fmt.format(*row) for row in data)]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="API URL returning books JSON (overrides --query)")
    parser.add_argument("--query", default="python", help="Open Library search term")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--db", default="output/books.db")
    args = parser.parse_args(argv)

    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    url = args.url or open_library_url(args.query, args.limit)
    try:
        books = normalize(get_json(url))
    except (ApiError, ValueError) as exc:
        raise SystemExit(f"Error: {exc}")
    with connect(args.db) as conn:
        saved = save_books(conn, books)
        total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        print(f"Fetched {len(books)} books, upserted {saved}; {total} books now in {args.db}\n")
        print(render_table(load_books(conn)))


if __name__ == "__main__":
    main()
