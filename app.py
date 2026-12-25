import json
import sqlite3
from contextlib import closing
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).parent
DB = BASE / "orders.db"
PORT = 8000


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql, args)
        return [dict(r) for r in cur.fetchall()]


def init_db():
    query("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY, name TEXT, phone TEXT, item TEXT,
        due TEXT, price INTEGER, paid INTEGER, done INTEGER DEFAULT 0)""")


def clean(data):
    name, phone, item = (str(data.get(k, "")).strip() for k in ("name", "phone", "item"))
    due = date.fromisoformat(str(data.get("due", ""))).isoformat()
    price, paid = int(data.get("price", 0)), int(data.get("paid") or 0)
    if not (name and item) or not 0 <= paid <= price <= 10_000_000:
        raise ValueError
    return name, phone, item, due, price, paid


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE / "static"), **kwargs)

    def reply(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def do_GET(self):
        if not self.local():
            return self.reply({"error": "forbidden"}, 403)
        if self.path == "/api/orders":
            return self.reply(query("SELECT * FROM orders ORDER BY done, due, id"))
        super().do_GET()

    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.reply({"error": "forbidden"}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 10_000:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if self.path == "/api/orders":
                query("INSERT INTO orders (name,phone,item,due,price,paid) VALUES (?,?,?,?,?,?)", clean(data))
            elif self.path == "/api/done":
                query("UPDATE orders SET done=1 WHERE id=?", (int(data["id"]),))
            elif self.path == "/api/paid":
                query("UPDATE orders SET paid=price WHERE id=?", (int(data["id"]),))
            elif self.path == "/api/delete":
                query("DELETE FROM orders WHERE id=?", (int(data["id"]),))
            else:
                return self.reply({"error": "not found"}, 404)
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply({"error": "Maloomat check karein. Advance qeemat se zyada nahi ho sakta."}, 400)
        self.reply({"ok": True})


if __name__ == "__main__":
    init_db()
    print(f"Open http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
