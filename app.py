"""
Local Web Server & REST API for CodeGuard (Title 3: Source Code Plagiarism Detector
and Structural Diff Engine).

Run with:
    python app.py
"""

from __future__ import annotations

import json
import mimetypes
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from dsa.engine import PlagiarismEngine

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
SAMPLE_PATH = BASE_DIR / "sample_submissions" / "submissions.json"

ENGINE = PlagiarismEngine()


def load_sample_dataset() -> None:
    with SAMPLE_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    ENGINE.load_submissions(data)


class PlagiarismHTTPHandler(BaseHTTPRequestHandler):
    """Serves the static dashboard and JSON API endpoints."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Keep terminal output clean during presentation
        pass

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path == "/api/reports":
            sort_by = params.get("sort_by", ["similarity"])[0]
            order = params.get("order", ["desc"])[0]
            query = params.get("q", [""])[0]
            min_sim = float(params.get("min_sim", ["0"])[0] or 0)
            data = ENGINE.get_ranked_reports(
                sort_by=sort_by,
                order=order,
                query=query,
                min_similarity=min_sim,
            )
            self._send_json(200, data)
            return

        if path == "/api/pair":
            pair_id = params.get("pair_id", [""])[0]
            mode = params.get("mode", ["raw"])[0]
            detail = ENGINE.get_pair_detail(pair_id, mode=mode)
            if detail is None:
                self._send_json(404, {"error": "Pair not found"})
                return
            self._send_json(200, detail)
            return

        if path == "/api/submissions":
            subs = [
                {
                    "author": s.author,
                    "filename": s.filename,
                    "language": s.language,
                    "submitted_at": s.submitted_at,
                    "token_count": len(s.normalized.tokens),
                }
                for s in ENGINE.sorted_submissions
            ]
            self._send_json(200, {"submissions": subs})
            return

        # Serve static frontend files
        rel_path = "index.html" if path == "/" else path.lstrip("/")
        file_path = (STATIC_DIR / rel_path).resolve()
        if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.is_file():
            self.send_error(404, "Not Found")
            return

        mime_type, _ = mimetypes.guess_type(str(file_path))
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        if path == "/api/revision/push":
            pair_id = str(body.get("pair_id", ""))
            label = str(body.get("label", "Edited Snapshot"))
            left_code = str(body.get("left_code", ""))
            right_code = str(body.get("right_code", ""))
            detail = ENGINE.push_revision(pair_id, label, left_code, right_code)
            if detail is None:
                self._send_json(404, {"error": "Pair not found"})
                return
            self._send_json(200, detail)
            return

        if path == "/api/revision/step":
            pair_id = str(body.get("pair_id", ""))
            direction = str(body.get("direction", "undo"))
            mode = str(body.get("mode", "raw"))
            detail = ENGINE.step_revision(pair_id, direction, mode=mode)
            if detail is None:
                self._send_json(404, {"error": "Pair not found"})
                return
            self._send_json(200, detail)
            return

        if path == "/api/submissions":
            required = ("author", "filename", "code")
            if not all(str(body.get(k, "")).strip() for k in required):
                self._send_json(400, {"error": "author, filename, and code are required"})
                return
            ENGINE.add_submission(
                {
                    "author": str(body["author"]).strip(),
                    "filename": str(body["filename"]).strip(),
                    "language": str(body.get("language") or "python").strip(),
                    "submitted_at": str(body.get("submitted_at") or "2026-12-12 23:00").strip(),
                    "code": str(body["code"]),
                }
            )
            self._send_json(200, {"status": "ok"})
            return

        if path == "/api/reset":
            ENGINE.history_stacks.clear()
            load_sample_dataset()
            self._send_json(200, {"status": "reset"})
            return

        self._send_json(404, {"error": "Endpoint not found"})


def main() -> None:
    load_sample_dataset()
    host = "127.0.0.1"
    port = 8000
    server = ThreadingHTTPServer((host, port), PlagiarismHTTPHandler)
    url = f"http://{host}:{port}"
    print(f"CodeGuard Plagiarism & Diff Engine running at {url}")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    main()
