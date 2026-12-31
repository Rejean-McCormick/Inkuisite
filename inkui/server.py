"""Loopback-only local workbench. Never serves the repository or answer bank."""
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .common import InkuiError, canonical, loads, require
from .exams import build_exam
from .storage import Store

ROOT = Path(__file__).resolve().parents[1]
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/logo_k.svg": ("logo_k.svg", "image/svg+xml"),
          "/education-observations.html": ("education-observations.html", "text/html; charset=utf-8"),
          "/education-observations.js": ("education-observations.js", "text/javascript; charset=utf-8"),
          "/education-observations.css": ("education-observations.css", "text/css; charset=utf-8"),
          "/facet-tokens.css": ("facet-tokens.css", "text/css; charset=utf-8"),
          "/facet-shared.css": ("facet-shared.css", "text/css; charset=utf-8")}


def create_server(bank, blueprint, db_path, port=8871):
    # Validate at startup, before accepting any session.
    build_exam(bank, blueprint)
    store = Store(db_path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # Do not log session tokens, answers or names.

        def reply(self, status, body, content_type="application/json; charset=utf-8"):
            if isinstance(body, dict):
                body = canonical(body).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            for key, value in {
                "Content-Type": content_type, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
            }.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def trusted_host(self):
            port = self.server.server_address[1]
            require(self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}, "Hôte local attendu")
            origin = self.headers.get("Origin")
            require(origin is None or origin == f"http://{self.headers.get('Host')}", "Origine différente refusée")

        def do_GET(self):
            try:
                self.trusted_host()
                path = urlsplit(self.path).path
                if path in STATIC:
                    filename, mime = STATIC[path]
                    return self.reply(200, (Path(__file__).parent / "web" / filename).read_bytes(), mime)
                if path == "/api/health":
                    return self.reply(200, {"status": "ok", "product": "Inkuisite", "version": "0.1.0"})
                if path.startswith("/api/results/"):
                    return self.reply(200, store.public_result(path.removeprefix("/api/results/")))
                self.reply(404, {"error": "Ressource introuvable"})
            except InkuiError as exc:
                self.reply(400, {"error": str(exc)})

        def do_POST(self):
            try:
                self.trusted_host()
                require(self.headers.get("Content-Type", "").split(";")[0] == "application/json", "JSON requis")
                require(self.headers.get("Transfer-Encoding") is None, "Transfert fragmenté non pris en charge")
                length = int(self.headers.get("Content-Length", "0"))
                require(0 < length <= 256000, "Corps de requête absent ou trop volumineux")
                self.connection.settimeout(10)
                payload = loads(self.rfile.read(length).decode("utf-8"))
                require(isinstance(payload, dict), "Objet JSON requis")
                path = urlsplit(self.path).path
                if path == "/api/start":
                    current = dict(blueprint, seed=secrets.token_hex(12))
                    return self.reply(201, store.create(build_exam(bank, current)))
                if path.startswith("/api/submit/"):
                    return self.reply(200, store.submit(path.removeprefix("/api/submit/"), payload))
                self.reply(404, {"error": "Ressource introuvable"})
            except (InkuiError, ValueError, UnicodeError) as exc:
                self.reply(400, {"error": str(exc)})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(bank, blueprint, db_path, port):
    server = create_server(bank, blueprint, db_path, port)
    print(f"Inkuisite · http://127.0.0.1:{server.server_address[1]} · Ctrl+C pour arrêter", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
