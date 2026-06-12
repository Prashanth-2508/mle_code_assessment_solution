from __future__ import annotations

import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

if __package__ is None:
    from pathlib import Path as _Path

    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
    __package__ = "record_matcher"

from .data import DATA_DIR, load_calendar, load_crm
from .matcher import best_matches, calendar_duplicates, score_all_pairs, score_pair, serialize_scores

STATIC_DIR = Path(__file__).resolve().parent / "frontend"

CRM = {record["crm_id"]: record for record in load_crm(DATA_DIR)}
CALENDAR = {record["event_id"]: record for record in load_calendar(DATA_DIR)}
SCORES = score_all_pairs(list(CRM.values()), list(CALENDAR.values()))


class Handler(BaseHTTPRequestHandler):
    def _json(self, status: int, payload: dict | list) -> None:
        body = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, filename: str) -> None:
        path = STATIC_DIR / filename
        if not path.exists() or not path.is_file():
            self._json(404, {"error": "Not found"})
            return
        body = path.read_bytes()
        content_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path in ("/", "/index.html"):
            self._serve_file("index.html")
            return
        if parsed.path == "/styles.css":
            self._serve_file("styles.css")
            return
        if parsed.path == "/script.js":
            self._serve_file("script.js")
            return
        if parsed.path == "/health":
            self._json(200, {"status": "ok"})
            return
        if parsed.path == "/matches":
            limit = int(params.get("limit", ["50"])[0])
            self._json(200, serialize_scores(best_matches(SCORES)[:limit]))
            return
        if parsed.path == "/score":
            crm_id = params.get("crm_id", [""])[0]
            calendar_id = params.get("calendar_id", [""])[0]
            if crm_id not in CRM or calendar_id not in CALENDAR:
                self._json(404, {"error": "Unknown crm_id or calendar_id"})
                return
            self._json(200, score_pair(CRM[crm_id], CALENDAR[calendar_id]).__dict__)
            return
        if parsed.path == "/duplicates/calendar":
            self._json(200, serialize_scores(calendar_duplicates(list(CALENDAR.values()))))
            return
        self._json(
            404,
            {
                "error": "Not found",
                "routes": ["/health", "/matches?limit=50", "/score?crm_id=CRM-1001&calendar_id=CAL-A1", "/duplicates/calendar"],
            },
        )


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Serve record matching predictions.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

