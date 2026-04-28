from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from restock_radar.analyzer import analyze_csv_text, save_report

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
SAMPLES = ROOT / "samples"
OUTPUTS = ROOT / "outputs"


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            path = "/index.html"
        if path == "/api/sample":
            self._send(200, (SAMPLES / "inventory_30_skus.csv").read_bytes(), "text/csv")
            return
        file_path = (WEB / path.lstrip("/")).resolve()
        if not str(file_path).startswith(str(WEB.resolve())) or not file_path.exists():
            self._send(404, b"Not found", "text/plain")
            return
        content_type = "text/html"
        if file_path.suffix == ".js":
            content_type = "text/javascript"
        elif file_path.suffix == ".css":
            content_type = "text/css"
        self._send(200, file_path.read_bytes(), content_type)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/analyze":
            self._send(404, b'{"error":"Not found"}')
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            csv_text = payload.get("csv_text", "")
            if not csv_text.strip():
                raise ValueError("No CSV text provided.")
            result = analyze_csv_text(csv_text)
            saved = save_report(result, OUTPUTS)
            result["saved_files"] = saved
            self._send(200, json.dumps(result).encode("utf-8"))
        except Exception as exc:
            body = json.dumps({"error": str(exc)}).encode("utf-8")
            self._send(400, body)


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8783), Handler)
    print("Restock Radar running at http://127.0.0.1:8783")
    server.serve_forever()


if __name__ == "__main__":
    main()
