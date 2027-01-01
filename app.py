import json
import os
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "switch.db"


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                is_on INTEGER NOT NULL CHECK (is_on IN (0, 1))
            )
            """
        )
        connection.execute(
            "INSERT OR IGNORE INTO app_state (id, is_on) VALUES (1, 0)"
        )
        connection.commit()


def read_state():
    with closing(sqlite3.connect(DB_PATH)) as connection:
        row = connection.execute(
            "SELECT is_on FROM app_state WHERE id = 1"
        ).fetchone()
    return {"on": bool(row[0])}


def toggle_state():
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute(
            "UPDATE app_state SET is_on = 1 - is_on WHERE id = 1"
        )
        connection.commit()
        row = connection.execute(
            "SELECT is_on FROM app_state WHERE id = 1"
        ).fetchone()
    return {"on": bool(row[0])}


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_body(status, "application/json; charset=utf-8", body)

    def do_GET(self):
        if self.path == "/":
            body = (BASE_DIR / "index.html").read_bytes()
            self.send_body(200, "text/html; charset=utf-8", body)
        elif self.path == "/api/state":
            self.send_json(read_state())
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path == "/api/toggle":
            self.send_json(toggle_state())
        else:
            self.send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "8000"))
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Application disponible sur http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
