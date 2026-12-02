import json
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread
from typing import Any
from urllib.parse import unquote


@dataclass(frozen=True)
class RecordedRequest:
    method: str
    path: str
    headers: dict[str, str]


class StubCreditServer:
    """Credit Score Service stub: records requests and returns a configured answer."""

    def __init__(self) -> None:
        self.requests: list[RecordedRequest] = []
        self._lock = Lock()
        self._status = 200
        self._body: Any = None
        self._delay = 0.0
        self._stopped = False
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self._server.daemon_threads = True
        self._server.handle_error = lambda request, client_address: None
        self._thread = Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> "StubCreditServer":
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        self._server.shutdown()
        self._server.server_close()

    def reply(
        self, credit_score: Any, has_overdue_debt: Any, applicant_id: str | None = None
    ) -> None:
        """Answer with a report; by default the applicant ID is copied from the request."""
        self.reply_json(
            lambda requested_id: {
                "applicantId": requested_id if applicant_id is None else applicant_id,
                "creditScore": credit_score,
                "hasOverdueDebt": has_overdue_debt,
            }
        )

    def reply_json(self, body: Any, status: int = 200) -> None:
        with self._lock:
            self._status = status
            self._body = body

    def reply_raw(self, body: str, status: int = 200) -> None:
        self.reply_json(body, status)

    def delay(self, seconds: float) -> None:
        with self._lock:
            self._delay = seconds

    def _make_handler(self) -> type[BaseHTTPRequestHandler]:
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                stub._handle(self)

            def do_POST(self) -> None:
                stub._handle(self)

            def log_message(self, format: str, *args: Any) -> None:
                pass

        return Handler

    def _handle(self, handler: BaseHTTPRequestHandler) -> None:
        with self._lock:
            self.requests.append(
                RecordedRequest(handler.command, handler.path, dict(handler.headers))
            )
            status, body, delay = self._status, self._body, self._delay

        time.sleep(delay)
        if callable(body):
            body = body(unquote(handler.path.rsplit("/", 1)[-1]))
        payload = (body if isinstance(body, str) else json.dumps(body)).encode()

        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(payload)))
        handler.end_headers()
        handler.wfile.write(payload)
