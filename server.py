"""Run with python server.py. Serves a local demo with no third-party Python dependencies."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import ModelUnavailable, lookup
from policy import EXAMPLES, POLICY, review

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"),
          "/vendor/react.min.js": ("vendor/react.min.js", "text/javascript"),
          "/vendor/react-dom.min.js": ("vendor/react-dom.min.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, mime="application/json"):
        payload = json.dumps(body, allow_nan=False).encode() if mime == "application/json" else body
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/api/policy":
            return self.reply(200, {"policy": POLICY, "examples": EXAMPLES})
        if self.path in ASSETS:
            file, mime = ASSETS[self.path]
            return self.reply(200, (WEB / file).read_bytes(), mime)
        self.reply(404, {"error": "Unknown resource."})

    def do_POST(self):
        if self.path not in ("/api/reviews", "/api/questions"):
            return self.reply(404, {"error": "Unknown resource."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Use application/json."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16000:
                return self.reply(413, {"error": "Send a nonempty request of at most 16 KB."})
            data = json.loads(self.rfile.read(length))
            if self.path == "/api/questions":
                if not isinstance(data, dict) or set(data) != {"question"}:
                    raise ValueError("Supply a question field.")
                result = lookup(data["question"])
            else:
                result = review(data)
            self.reply(200, result)
        except ModelUnavailable as exc:
            self.reply(503, {"error": str(exc)})
        except (ValueError, UnicodeError, RecursionError) as exc:
            self.reply(400, {"error": str(exc)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", options.port), Handler) as server:
        print(f"Open http://127.0.0.1:{options.port}", flush=True)
        server.serve_forever()
