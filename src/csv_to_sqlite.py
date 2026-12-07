"""Task 3 - Import users from a CSV file into SQLite.

- Validates every row (name present, email well-formed) and reports what was skipped and why.
- Normalises emails (trimmed, lower-case) and enforces uniqueness in the database itself.
- Inserts in batches inside one transaction, so a crash never leaves a half-imported file.
- Safe to re-run: existing emails are skipped (default) or updated with --upsert.

Usage:
    python src/csv_to_sqlite.py data/users.csv
    python src/csv_to_sqlite.py data/users.csv --db output/users.db --upsert
"""
from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
REQUIRED_COLUMNS = {"name", "email"}
BATCH_SIZE = 500

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL CHECK (length(trim(name)) > 0),
    email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass
class ImportReport:
    read: int = 0
    inserted: int = 0
    updated: int = 0
    duplicates: int = 0
    invalid: list[str] = field(default_factory=list)


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def validate(row: dict[str, str], line_no: int) -> tuple[tuple[str, str] | None, str | None]:
    name = " ".join((row.get("name") or "").split())  # trim + collapse inner spaces
    email = (row.get("email") or "").strip().lower()
    if not name:
        return None, f"line {line_no}: missing name"
    if not EMAIL_RE.match(email):
        return None, f"line {line_no}: invalid email {email!r}"
    return (name, email), None


def import_csv(csv_path: str | Path, conn: sqlite3.Connection, upsert: bool = False) -> ImportReport:
    report = ImportReport()
    seen: set[str] = set()  # catches duplicates inside the same file
    batch: list[tuple[str, str]] = []

    sql = (
        "INSERT INTO users (name, email) VALUES (?, ?) "
        + ("ON CONFLICT(email) DO UPDATE SET name = excluded.name" if upsert else "ON CONFLICT(email) DO NOTHING")
    )

    def flush() -> None:
        before = conn.total_changes
        existing = {
            r[0] for r in conn.execute(
                f"SELECT email FROM users WHERE email IN ({','.join('?' * len(batch))})", [e for _, e in batch]
            )
        } if batch else set()
        conn.executemany(sql, batch)
        changed = conn.total_changes - before
        if upsert:
            report.updated += len(existing)
            report.inserted += changed - len(existing)
        else:
            report.inserted += changed
            report.duplicates += len(batch) - changed
        batch.clear()

    with open(csv_path, newline="", encoding="utf-8-sig") as fh:  # utf-8-sig strips an Excel BOM
        reader = csv.DictReader(fh)
        headers = {h.strip().lower() for h in (reader.fieldnames or [])}
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError(f"CSV is missing required column(s): {', '.join(sorted(missing))}")

        with conn:  # one transaction for the whole file
            for line_no, raw in enumerate(reader, start=2):  # line 1 is the header
                report.read += 1
                row = {(k or "").strip().lower(): v for k, v in raw.items()}
                record, error = validate(row, line_no)
                if error:
                    report.invalid.append(error)
                    continue
                if record[1] in seen:
                    report.duplicates += 1
                    continue
                seen.add(record[1])
                batch.append(record)
                if len(batch) >= BATCH_SIZE:
                    flush()
            flush()
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv_path")
    parser.add_argument("--db", default="output/users.db")
    parser.add_argument("--upsert", action="store_true", help="update the name when the email already exists")
    args = parser.parse_args(argv)

    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    with connect(args.db) as conn:
        try:
            r = import_csv(args.csv_path, conn, upsert=args.upsert)
        except (ValueError, OSError) as exc:
            raise SystemExit(f"Error: {exc}")
        total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    print(f"Rows read: {r.read} | inserted: {r.inserted} | updated: {r.updated} | "
          f"duplicates skipped: {r.duplicates} | invalid: {len(r.invalid)}")
    for reason in r.invalid:
        print(f"  skipped -> {reason}")
    print(f"{total} users now in {args.db}")


if __name__ == "__main__":
    main()
