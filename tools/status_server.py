#!/usr/bin/env python3
"""Serve status.html and proxy the shifter engine API on one local origin.

    python tools/status_server.py
    python tools/status_server.py --host 0.0.0.0 --port 8090 --api-port 8000

The page is static. /health, /v1/models and /v1/chat/completions are sent to
the engine server (serve.py) and streamed back unchanged. Only those three
paths are proxied. Standard library only.
"""

import argparse
import http.client
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "status.html"
DEFAULT_LOG = ROOT / "serve.log"
PROXY_GET = ("/health", "/v1/models", "/status")
PROXY_POST = ("/v1/chat/completions",)


def display_url(host, port):
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return f"http://{host}:{port}"


def tail_lines(path, count, block=65536):
    """Return the last `count` lines of a text file (decoded as UTF-8)."""
    size = path.stat().st_size
    with path.open("rb") as f:
        data = b""
        pos = size
        while pos > 0 and data.count(b"\n") <= count:
            step = min(block, pos)
            pos -= step
            f.seek(pos)
            data = f.read(step) + data
    return data.decode("utf-8", "replace").splitlines()[-count:]


class StatusServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "ShifterStatus"
    sys_version = ""

    api_host = "127.0.0.1"
    api_port = 8000
    poll_ms = 2000
    engine_url = "http://127.0.0.1:8000"
    log_file = None

    # Polling every couple of seconds would flood the terminal. Keep it quiet.
    def log_message(self, fmt, *args):
        return

    def _send_bytes(self, code, body, content_type, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self._send_bytes(code, body, "application/json; charset=utf-8")

    def _send_upstream_error(self):
        self._send_json(502, {"error": {
            "message": "engine server is not reachable",
            "type": "server_error",
        }})

    def _serve_page(self):
        try:
            body = STATUS_PAGE.read_bytes()
        except OSError:
            self._send_json(500, {"error": {
                "message": "status.html is missing",
                "type": "server_error",
            }})
            return
        self._send_bytes(200, body, "text/html; charset=utf-8")

    def _serve_config(self):
        self._send_json(200, {
            "engine_host": self.api_host,
            "engine_port": self.api_port,
            "engine_url": self.engine_url,
            "poll_ms": self.poll_ms,
        })

    def _serve_log(self, query):
        try:
            count = int((parse_qs(query).get("lines") or ["200"])[0])
        except ValueError:
            count = 200
        count = max(10, min(2000, count))
        path = self.log_file or DEFAULT_LOG
        try:
            lines = tail_lines(path, count)
            mtime = path.stat().st_mtime
        except OSError as exc:
            self._send_json(200, {"path": str(path), "lines": [],
                                  "error": exc.strerror or str(exc)})
            return
        self._send_json(200, {"path": path.name, "lines": lines, "mtime": mtime})

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path in ("/", "/status.html"):
            self._serve_page()
        elif path == "/status/config":
            self._serve_config()
        elif path == "/log":
            self._serve_log(urlsplit(self.path).query)
        elif path == "/favicon.ico":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif path in PROXY_GET:
            self._proxy("GET", path)
        else:
            self._send_json(404, {"error": {"message": "not found"}})

    def do_HEAD(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path in ("/", "/status.html"):
            self._serve_page()
        elif path in PROXY_GET:
            self._proxy("GET", path)
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_POST(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path not in PROXY_POST:
            self._send_json(404, {"error": {"message": "not found"}})
            return
        self._proxy("POST", path)

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0:
            self._send_json(400, {"error": {
                "message": "invalid Content-Length",
                "type": "invalid_request_error",
            }})
            return None
        return self.rfile.read(length) if length else b""

    def _proxy(self, method, path):
        body = None
        if method == "POST":
            body = self._read_body()
            if body is None:
                return
        timeout = 3 if path == "/health" else 5
        if method == "POST":
            # A queued chat request may wait for a long prefill. Do not time it out.
            timeout = 3600
        conn = http.client.HTTPConnection(self.api_host, self.api_port, timeout=timeout)
        try:
            try:
                conn.connect()
            except OSError:
                self._send_upstream_error()
                return
            headers = {"Accept": "text/event-stream, application/json"}
            if body is not None:
                headers["Content-Type"] = "application/json"
                headers["Content-Length"] = str(len(body))
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
        except OSError:
            conn.close()
            self._send_upstream_error()
            return

        content_type = resp.getheader("Content-Type", "application/json")
        if resp.status == 200 and "text/event-stream" in content_type.lower():
            self._relay_stream(resp, conn)
            return

        try:
            try:
                data = resp.read()
            except OSError:
                self._send_upstream_error()
                return
            self.send_response(resp.status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if method != "HEAD":
                self.wfile.write(data)
        except OSError:
            pass
        finally:
            resp.close()
            conn.close()

    def _relay_stream(self, resp, conn):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                line = resp.readline()
                if not line:
                    break
                self.wfile.write(line)
                self.wfile.flush()
        except OSError:
            # The page closed the stream (Stop, reload, or closed tab). Closing
            # the upstream socket lets serve.py stop and rewind the engine.
            pass
        finally:
            try:
                resp.close()
            finally:
                conn.close()


def main():
    ap = argparse.ArgumentParser(
        description="Serve the shifter status page and proxy its OpenAI API."
    )
    ap.add_argument("--host", default="0.0.0.0",
                    help="Address for this status page (default: 0.0.0.0, reachable from the LAN)")
    ap.add_argument("--port", "--status-port", dest="port", type=int, default=8090,
                    help="Port for this status page (default: 8090)")
    ap.add_argument("--api-host", "--engine-host", dest="api_host", default="127.0.0.1",
                    help="shifter serve.py host (default: 127.0.0.1)")
    ap.add_argument("--api-port", "--engine-port", dest="api_port", type=int, default=8000,
                    help="shifter serve.py port (default: 8000)")
    ap.add_argument("--poll-ms", type=int, default=2000,
                    help="Status poll interval in milliseconds (default: 2000)")
    ap.add_argument("--log-file", default=str(DEFAULT_LOG),
                    help=f"Server log shown on the page (default: {DEFAULT_LOG})")
    args = ap.parse_args()

    if not STATUS_PAGE.is_file():
        sys.exit(f"status server: {STATUS_PAGE} not found")
    poll_ms = max(500, min(60000, args.poll_ms))
    Handler.api_host = args.api_host
    Handler.api_port = args.api_port
    Handler.poll_ms = poll_ms
    Handler.engine_url = display_url(args.api_host, args.api_port)
    Handler.log_file = Path(args.log_file).expanduser()

    try:
        srv = StatusServer((args.host, args.port), Handler)
    except OSError as exc:
        sys.exit(f"status server: cannot listen on {args.host}:{args.port}: {exc.strerror or exc}")

    shown_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    page_url = display_url(shown_host, srv.server_address[1])
    sys.stderr.write(f"status page: {page_url}/status.html\n")
    sys.stderr.write(f"engine API:  {Handler.engine_url}\n")
    sys.stderr.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
