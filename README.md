# AccuKnox AI Security Engineer – Assignment 1 (Problem Statement 1)

Harsh Vadher · B.Tech CSE (Software Engineering), VIT Vellore · [github.com/HarshVadher12](https://github.com/HarshVadher12)

> **Written answers for every part of the assignment** (Problem Statement 1, Assignment 2 and Assignment 3), including the LLM chatbot architecture diagram, are in **[ANSWERS.md](ANSWERS.md)**.

Three small, tested Python tools for Problem Statement 1:

| Task | Script | What it does |
| --- | --- | --- |
| 1. API → SQLite → display | `src/books_to_sqlite.py` | Fetches books (title, author, year), upserts them into SQLite, prints a table |
| 2. API → average → bar chart | `src/scores_chart.py` | Fetches student scores, validates them, computes the average and stats, saves a bar chart PNG |
| 3. CSV → SQLite | `src/csv_to_sqlite.py` | Validates and imports users (name, email) into SQLite, with dedupe and an optional upsert mode |

Shared pieces: `src/http_client.py` (stdlib HTTP GET with retries/backoff) and `src/mock_api.py` (a local REST API serving the sample data in `data/`, so everything runs offline).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/mock_api.py --port 8000 &                   # local API: /books and /scores

python src/books_to_sqlite.py --url http://127.0.0.1:8000/books
python src/books_to_sqlite.py --query "machine learning"   # live Open Library API
python src/scores_chart.py --url http://127.0.0.1:8000/scores
python src/csv_to_sqlite.py data/users.csv                  # add --upsert to update names

python -m pytest -q                                    # 10 tests
```

Outputs land in `output/` (`books.db`, `users.db`, `scores_chart.png`).

## Sample output

```
== Task 1 ==
Fetched 9 books, upserted 9; 9 books now in output/books.db
Title                                       | Author                       | Year
--------------------------------------------+------------------------------+-----
The Pragmatic Programmer                    | Andrew Hunt, David Thomas    | 1999
Security Engineering                        | Ross Anderson                | 2001
...

== Task 2 ==
Valid records: 10  |  rejected: 2
  skipped -> record 10: missing or non-numeric score
  skipped -> record 11 (Priya): score 104.0 outside 0-100
Average score: 78.0  (median 79.5, min 55.0, max 97.0, std dev 12.53)

== Task 3 ==
Rows read: 8 | inserted: 5 | updated: 0 | duplicates skipped: 1 | invalid: 2
  skipped -> line 5: invalid email 'isha.kapoor@example'
  skipped -> line 6: missing name
```

![Scores chart](output/scores_chart.png)

## Assumptions

**General**
- Python 3.10+. Only runtime dependency: `matplotlib` (HTTP uses the standard library, so there is nothing else to install).
- SQLite files are local and single-user; each script creates its schema if it is missing (`CREATE TABLE IF NOT EXISTS`).
- All SQL uses parameterised queries (no string formatting of values), so input data cannot inject SQL.
- Only `http://` / `https://` URLs are accepted by the HTTP client. Transient failures (timeouts, 429, 5xx) are retried 3 times with exponential backoff; 4xx fails fast.

**Task 1 – Books**
- Default source is the public Open Library search API (`openlibrary.org/search.json`); no key is needed. It returns `docs[]` with `title`, `author_name[]`, `first_publish_year`, which are mapped to title / author / publication_year.
- Any API returning a plain JSON list of `{id, title, author, publication_year}` also works (that is what the mock serves).
- Records with no title are skipped; a missing author becomes `Unknown`; a non-numeric year becomes `NULL`. Multiple authors are joined (first three).
- Each book has a stable `external_id` (Open Library `key` or the API's `id`) with a `UNIQUE` constraint, and inserts are upserts, so re-running never duplicates rows.
- "Display" means a formatted console table ordered by publication year.

**Task 2 – Scores**
- No public student-scores API exists, so the API is the bundled mock (`GET /scores`). Its contract is a JSON list (or `{"students": [...]}`) of `{student_id, name, score}`.
- Scores are on a 0–100 scale. Non-numeric or out-of-range scores and records with no name are rejected and reported, not silently dropped, and are excluded from the average.
- "Average" is the arithmetic mean of valid scores; median, min, max and population std dev are reported alongside it.
- The chart sorts students by score, shows the value on each bar, draws the class average as a dashed line, and highlights students at or above it.

**Task 3 – CSV import**
- The CSV has a header row containing at least `name` and `email` (case-insensitive; extra columns are ignored). UTF-8, with or without an Excel BOM.
- Emails are trimmed and lower-cased; names are trimmed with inner whitespace collapsed. Emails are validated with a pragmatic regex (not full RFC 5322).
- Email is the unique key (`UNIQUE COLLATE NOCASE`). Duplicates within the file and against existing rows are skipped by default; `--upsert` updates the name instead.
- The whole file is imported in one transaction, in batches of 500 rows with `executemany`, so a failure leaves the database unchanged.

## Project layout

```
src/        the three task scripts + http_client.py + mock_api.py
data/       sample books.json, scores.json, users.csv (each includes deliberately bad rows)
tests/      pytest suite: unit tests + end-to-end runs against the mock API
output/     generated databases and chart (git-ignored except the sample chart)
```
