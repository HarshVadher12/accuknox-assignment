import books_to_sqlite as b


def test_normalize_handles_plain_list_and_skips_bad_records():
    books = b.normalize([
        {"id": "1", "title": "A", "author": "X", "publication_year": 2001},
        {"id": "2", "title": "", "author": "Y"},
        {"id": "3", "title": "C", "author": None, "publication_year": "n/a"},
    ])
    assert [x.title for x in books] == ["A", "C"]
    assert books[1].author == "Unknown" and books[1].publication_year is None


def test_normalize_handles_open_library_shape():
    payload = {"docs": [{"key": "/works/OL1W", "title": "T", "author_name": ["P", "Q"], "first_publish_year": 1990}]}
    (book,) = b.normalize(payload)
    assert book == b.Book("/works/OL1W", "T", "P, Q", 1990)


def test_end_to_end_is_idempotent(api_base, tmp_path, capsys):
    db = tmp_path / "books.db"
    b.main(["--url", f"{api_base}/books", "--db", str(db)])
    b.main(["--url", f"{api_base}/books", "--db", str(db)])  # second run must not duplicate
    with b.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 9
    assert "Fluent Python" in capsys.readouterr().out
