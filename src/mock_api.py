"""Local mock REST API so every task runs offline and in tests.

Endpoints:
    GET /books   -> JSON list of {id, title, author, publication_year}
    GET /scores  -> JSON list of {student_id, name, score}

Usage:
    python src/mock_api.py --port 8000
"""
from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROUTES = {"/books": DATA_DIR / "books.json", "/scores": DATA_DIR / "scores.json"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        path = self.path.split("?", 1)[0]
        file = ROUTES.get(path)
        if file is None:
            self._send(404, {"error": f"unknown endpoint {path}"})
            return
        self._send(200, json.loads(file.read_text()))

    def _send(self, status: int, body: object) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:  # keep test output quiet
        pass


def start(port: int = 0) -> ThreadingHTTPServer:
    """Start the server on a background thread; port 0 picks a free port."""
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    srv = ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Handler)
    print(f"Mock API on http://127.0.0.1:{srv.server_port} (endpoints: {', '.join(ROUTES)})")
    srv.serve_forever()
