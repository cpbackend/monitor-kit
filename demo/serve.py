# -*- coding: utf-8 -*-
"""Offline demo server for MonitorKit.

Three endpoints, each with its own call counter so a demo is deterministic:

    /price    1st call 100.0, 2nd 104.0 (+4%), 3rd 99.0
    /catalog  1st call 2 items, 2nd 3 items, 3rd 4 items
    /page     1st call "in stock", 2nd "sold out", 3rd "in stock"

Run standalone:  python demo/serve.py
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading

_lock = threading.Lock()
_calls = {"price": 0, "catalog": 0, "page": 0}

PRICES = [100.0, 104.0, 99.0]
CATALOG = ["SKU-100", "SKU-101", "SKU-102", "SKU-103"]


def reset():
    """Reset all endpoint counters (used by tests)."""
    with _lock:
        for key in _calls:
            _calls[key] = 0


def _next(kind):
    with _lock:
        _calls[kind] += 1
        return _calls[kind]


class DemoHandler(BaseHTTPRequestHandler):
    server_version = "MonitorKitDemo/1.0"

    def log_message(self, fmt, *args):  # keep demo output readable
        pass

    def _send(self, code, body, content_type):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802 - stdlib naming
        path = self.path.split("?", 1)[0]

        if path == "/robots.txt":
            self._send(200, "User-agent: *\nAllow: /\n", "text/plain; charset=utf-8")

        elif path == "/price":
            n = _next("price")
            price = PRICES[(n - 1) % len(PRICES)]
            self._send(200, json.dumps({"symbol": "DEMO", "price": price}), "application/json")

        elif path == "/catalog":
            n = _next("catalog")
            ids = CATALOG[: min(2 + (n - 1), len(CATALOG))]
            self._send(200, json.dumps({"ids": ids}), "application/json")

        elif path == "/page":
            n = _next("page")
            status = "sold out" if n % 2 == 0 else "in stock"
            html = (
                "<!doctype html><html><head><title>Demo Shop</title></head><body>"
                "<h1>Demo Shop</h1>"
                '<p id="status">%s</p>'
                "</body></html>" % status
            )
            self._send(200, html, "text/html; charset=utf-8")

        elif path == "/health":
            self._send(200, "ok", "text/plain; charset=utf-8")

        else:
            self._send(404, "not found", "text/plain; charset=utf-8")


def make_server(port=8765, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), DemoHandler)


def start_server(port=8765, host="127.0.0.1"):
    """Start in a daemon thread. Returns (httpd, thread, actual_port)."""
    httpd = make_server(port, host)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread, httpd.server_address[1]


if __name__ == "__main__":
    server = make_server(8765)
    print("demo server: http://127.0.0.1:8765")
    print("endpoints: /price /catalog /page /robots.txt")
    print("Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
