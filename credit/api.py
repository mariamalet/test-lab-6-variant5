import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .errors import CreditServiceUnavailableError
from .models import Application, Evaluation
from .service import ApplicationService

EVALUATE_PATH = "/applications/evaluate"


class InvalidRequestError(ValueError):
    pass


def create_server(
    service: ApplicationService, host: str = "127.0.0.1", port: int = 8080
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), EvaluateHandler)
    server.daemon_threads = True
    server.service = service  # type: ignore[attr-defined]
    return server


def parse_application(payload: Any) -> Application:
    if not isinstance(payload, dict):
        raise InvalidRequestError("The request body must be a JSON object.")

    applicant_id = payload.get("applicantId")
    if not isinstance(applicant_id, str) or not applicant_id:
        raise InvalidRequestError("applicantId must be a non-empty string.")

    numbers = {}
    for field in ("age", "monthlyIncome", "amount"):
        value = payload.get(field)
        if not isinstance(value, int) or isinstance(value, bool):
            raise InvalidRequestError(f"{field} must be an integer.")
        numbers[field] = value

    return Application(
        applicant_id, numbers["age"], numbers["monthlyIncome"], numbers["amount"]
    )


def evaluation_to_json(evaluation: Evaluation) -> dict[str, Any]:
    return {
        "decision": evaluation.decision.value,
        "reasons": [reason.value for reason in evaluation.reasons],
    }


class EvaluateHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != EVALUATE_PATH:
            self._send_json(404, {"error": "NOT_FOUND"})
            return

        try:
            application = parse_application(self._read_json())
        except InvalidRequestError as error:
            self._send_json(400, {"error": "INVALID_REQUEST", "message": str(error)})
            return

        try:
            evaluation = self.server.service.evaluate(application)  # type: ignore[attr-defined]
        except CreditServiceUnavailableError:
            self._send_json(503, {"error": "CREDIT_SERVICE_UNAVAILABLE"})
            return

        self._send_json(200, evaluation_to_json(evaluation))

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _read_json(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length))
        except ValueError as error:
            raise InvalidRequestError("The request body is not valid JSON.") from error

    def _send_json(self, status: int, body: dict[str, Any]) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
