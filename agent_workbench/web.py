"""Minimal local dashboard for reviewing runs."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .app import create_model, run_agent
from .runtime import AgentError
from .storage import RunStore


def serve(host: str, port: int, demo: bool, database: str) -> None:
    store = RunStore(database)
    model = create_model(demo=demo, env=__import__("os").environ)

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, value: object, status: int = 200) -> None:
            body = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/runs":
                self.send_json(store.list_runs())
                return
            if path.startswith("/api/runs/"):
                self.send_json(store.events(int(path.rsplit("/", 1)[1])))
                return
            body = b"<h1>VulnSeek</h1><p>POST /api/runs with {\"prompt\": \"...\"}</p>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if urlparse(self.path).path != "/api/runs":
                self.send_json({"error": "Not found"}, 404)
                return
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                prompt = data["prompt"]
                run_id = store.start(prompt)
                answer = run_agent(prompt, model, on_event=lambda event: store.event(run_id, event))
                store.finish(run_id, "completed", answer)
                self.send_json({"id": run_id, "answer": answer})
            except (AgentError, KeyError, TypeError, ValueError) as error:
                if "run_id" in locals():
                    store.finish(run_id, "failed")
                self.send_json({"error": str(error)}, 400)

    ThreadingHTTPServer((host, port), Handler).serve_forever()
