"""The page, plus a live lookup endpoint for tokens that are not in the demo set.

The page itself needs no server and no key: its data is baked in. The server exists so the same
interface can answer for *any* token, which is what the API key in `.env` is for — the key stays on
the machine and the browser never sees it.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import export, snapshot


def serve(host: str = "127.0.0.1", port: int = 8790) -> None:
    data = snapshot.load()
    page = export.render(data).encode("utf-8")
    client = snapshot.client()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str, status: int = 200):
            self.send_response(status)
            self.send_header("content-type", ctype)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                self._send(page, "text/html; charset=utf-8")
            elif parsed.path == "/api/check":
                query = (parse_qs(parsed.query).get("q") or [""])[0].strip()
                usd = float((parse_qs(parsed.query).get("usd") or ["250"])[0] or 250)
                if not query:
                    self._send(b'{"error":"q is required"}', "application/json", 400)
                    return
                try:
                    result = snapshot.check(client, query, usd=usd)
                except Exception as error:  # keep the page usable when the API is unhappy
                    self._send(json.dumps({"error": str(error)}).encode(), "application/json", 502)
                    return
                self._send(json.dumps(result).encode(), "application/json")
            else:
                self._send(b'{"error":"not found"}', "application/json", 404)

        def log_message(self, *args):
            pass

    print(f"Trade Check on http://{host}:{port} · live lookup at /api/check?q=BONK&usd=250")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
