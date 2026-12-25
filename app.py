"""Local interface for receiving and checking music deliveries."""
import argparse
import json
import sqlite3
import tempfile
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from passport import passport
from studio import open_database, submit

ROOT = Path(__file__).resolve().parent
LIMIT = 32 * 1024 * 1024
STATIC = {
    "/": ("docs/index.html", "text/html; charset=utf-8"),
    "/style.css": ("docs/style.css", "text/css; charset=utf-8"),
    "/app.js": ("docs/app.js", "text/javascript; charset=utf-8"),
    "/menu_v1.wav": ("menu_v1.wav", "audio/wav"),
    "/menu_v2.wav": ("menu_v2.wav", "audio/wav"),
}


def order_data(db):
    brief = db.execute(
        "SELECT b.title,c.name,b.rate,b.channels,b.bits,b.seconds "
        "FROM brief b JOIN client c ON c.id=b.client_id WHERE b.id=229"
    ).fetchone()
    versions = []
    for row in db.execute(
        "SELECT id,version,filename,rate,channels,bits,frames "
        "FROM revision WHERE brief_id=229 ORDER BY version"
    ):
        key, version, name, rate, channels, bits, frames = row
        codes = [item[0] for item in db.execute(
            "SELECT code FROM finding WHERE revision_id=? ORDER BY code", (key,)
        )]
        versions.append(dict(version=version, filename=name, rate=rate,
                             channels=channels, bits=bits, frames=frames, codes=codes))
    return dict(title=brief[0], client=brief[1].replace("Учебная игровая студия", "Игровая студия"), requirements=list(brief[2:]),
                versions=versions, passport=passport(db, 229).replace("Учебная игровая студия", "Игровая студия"))


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, data):
        self.respond(status, "application/json; charset=utf-8",
                     json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def get_order(self):
        db = open_database(self.server.database, "ro")
        try:
            with db:
                db.execute("BEGIN")
                return order_data(db)
        finally:
            db.close()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/order":
            try:
                self.json(200, self.get_order())
            except (sqlite3.Error, ValueError):
                self.json(500, {"error": "Не удалось прочитать заказ"})
        elif path in STATIC:
            filename, content_type = STATIC[path]
            self.respond(200, content_type, (ROOT / filename).read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/revision":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            version = int(self.headers["X-Version"])
            name = unquote(self.headers["X-Filename"])
            if not (0 < length <= LIMIT and version > 0):
                raise ValueError("Укажите номер версии и WAV до 32 МБ")
            if not name or Path(name).name != name or "/" in name or "\\" in name:
                raise ValueError("Недопустимое имя файла")
            if self.headers.get("Content-Type") != "application/octet-stream":
                raise ValueError("Выберите WAV-файл")
            data = self.rfile.read(length)
            if len(data) != length:
                raise ValueError("Неполная загрузка")
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / name
                path.write_bytes(data)
                db = open_database(self.server.database)
                try:
                    codes = submit(db, 229, version, path)
                finally:
                    db.close()
            self.json(201, {"codes": codes, "order": self.get_order()})
        except sqlite3.IntegrityError:
            self.json(409, {"error": "Этот номер версии уже занят"})
        except (ValueError, KeyError, TypeError, OSError, EOFError, wave.Error) as error:
            self.json(400, {"error": str(error) or "Некорректный WAV"})
        except sqlite3.Error:
            self.json(500, {"error": "Запись в базе не выполнена"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "studio.sqlite")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    db = open_database(args.db, "ro")
    db.close()
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.database = args.db
        print(f"MusicOrder: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
