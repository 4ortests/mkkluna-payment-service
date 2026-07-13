from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer


class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError:
            payload = raw_body.decode(errors="replace")

        timestamp = datetime.now(timezone.utc).isoformat()
        print(f"[{timestamp}] webhook received: {payload}")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"received": true}')

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    port = 9000
    server = HTTPServer(("0.0.0.0", port), WebhookHandler)
    print(f"webhook receiver listening on http://localhost:{port}")
    server.serve_forever()
