"""Run Delta's local, single-writer assistant. No external HTTP endpoints."""

from __future__ import annotations

import argparse
import json
import mimetypes
import secrets
import sys
import webbrowser
from http.client import HTTPConnection, HTTPException
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integration.model_runtime.model_registry import discover_local_models
from orchestration.runtime.assistant import DeltaAssistant

STATIC = ROOT / "ui" / "assistant"
DEFAULT_STORE = ROOT / "data" / "runtime" / "assistant"
PUBLIC = {"index.html", "app.css", "app.js", "icons.js", "delta.svg"}


@contextmanager
def writer(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / "writer.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Delta is already running with this store.") from exc
        yield


class AssistantServer(ThreadingHTTPServer):
    daemon_threads = False

    def __init__(self, root: Path, port=0):
        self.assistant = DeltaAssistant(root)
        self.token = secrets.token_urlsafe(32)
        self.models = {"none": "Delta only"}
        labels = {"phi3": "Phi-3 Mini", "phi4": "Phi-4 Mini", "qwen": "Qwen 2.5"}
        for name, spec in discover_local_models().items():
            label = labels.get(spec.family, name)
            self.models[name] = label if label not in self.models.values() else name
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = f"http://{self.host}"
        self.default_store = root.resolve() == DEFAULT_STORE.resolve()
        self.assistant.idle.start()

    def server_close(self):
        self.assistant.idle.close()
        super().server_close()
        self.assistant.source.close()


class Handler(BaseHTTPRequestHandler):
    server: AssistantServer

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, *args):
        pass

    def send(self, status, data, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send(403, {})
        path = urlsplit(self.path).path.removeprefix("/") or "index.html"
        if path == "session":
            if self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
                return self.send(403, {})
            return self.send(200, {"application": "delta-assistant-v1", "token": self.server.token,
                                   "default_store": self.server.default_store,
                                   "models": self.server.models})
        if path not in PUBLIC:
            return self.send(404, {})
        mime = "text/javascript" if path.endswith(".js") else mimetypes.guess_type(path)[0]
        self.send(200, (STATIC / path).read_bytes(), mime or "text/plain")

    def do_POST(self):
        if (self.headers.get("Host") != self.server.host or self.headers.get("Origin") != self.server.origin
                or self.headers.get("X-Delta-Session") != self.server.token
                or self.headers.get_content_type() != "application/json"):
            return self.send(403, {"error": "Reopen Delta to reconnect."})
        app = self.server.assistant
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.send(413, {"error": "Request size outside the limit."})
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Expected a request object.")
            if self.path == "/stop" and body == {"confirm": "stop"}:
                # This handler runs outside serve_forever's thread. Existing
                # requests finish before server_close releases the writer.
                app.idle.halt.set()
                self.server.shutdown()
                return self.send(200, {"stopped": True})
            def field(key):
                value = body.get(key, "")
                if not isinstance(value, str):
                    raise ValueError("Expected text.")
                return value

            model = field("model") or "none"
            if self.path != "/state":
                app.idle.touch()
            if model not in self.server.models:
                raise ValueError("Choose an available local information source.")
            actions = {
                "/state": lambda: app.state(field("thread"), limit=40, before=field("before")),
                "/ask": lambda: app.ask(field("text"), thread=field("thread"), model=model),
                "/teach": lambda: app.teach(field("key"), field("value"), replaces=field("replaces")),
                "/feedback": lambda: app.feedback(field("turn"), field("target"), field("check")),
                "/undo": lambda: app.undo(field("expected")),
                "/withhold": lambda: app.withhold(field("turn"), field("reason")),
                "/train": lambda: app.train(field("name"), body.get("examples"), body.get("check")),
                "/retire": lambda: app.retire(field("target")),
                "/research": lambda: app.idle.set_enabled(body.get("enabled")),
                "/topic": lambda: app.idle.approve(field("title")),
            }
            if self.path not in actions:
                return self.send(404, {})
            result = actions[self.path]()
        except (json.JSONDecodeError, UnicodeError, RecursionError, OverflowError):
            return self.send(400, {"error": "Unreadable request or stored data. No automatic reset."})
        except ValueError as exc:
            return self.send(400, {"error": str(exc)})
        except Exception as exc:
            print(f"Delta request failed: {type(exc).__name__}", file=sys.stderr)
            return self.send(500, {"error": "The operation failed. Check the local console."})
        self.send(200, result or {})


def reopen(port):
    conn = HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        conn.request("GET", "/session")
        response = conn.getresponse()
        session = json.loads(response.read(16384)) if response.status == 200 else {}
        if session.get("application") == "delta-assistant-v1" and session.get("default_store") is True:
            webbrowser.open(f"http://127.0.0.1:{port}")
            return True
    except (HTTPException, OSError, ValueError, AttributeError):
        pass
    finally:
        conn.close()
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=DEFAULT_STORE)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    if args.open and args.store == DEFAULT_STORE and args.port and reopen(args.port):
        return
    with writer(args.store), AssistantServer(args.store, args.port) as server:
        print(f"Delta: {server.origin} (Ctrl+C to stop)", flush=True)
        if args.open:
            webbrowser.open(server.origin)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
