import os
from collections.abc import Mapping
from dataclasses import dataclass
from threading import Thread

from .api import create_server
from .credit_client import HttpCreditScoreClient
from .repository import SqliteApplicationRepository
from .service import ApplicationService


@dataclass(frozen=True)
class Settings:
    credit_service_url: str
    db_path: str
    host: str = "127.0.0.1"
    port: int = 8080
    credit_timeout: float = 2.0

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> "Settings":
        return cls(
            credit_service_url=environ["CREDIT_SERVICE_URL"],
            db_path=environ.get("DB_PATH", "credit.sqlite3"),
            host=environ.get("HOST", "127.0.0.1"),
            port=int(environ.get("PORT", "8080")),
            credit_timeout=float(environ.get("CREDIT_TIMEOUT", "2.0")),
        )


class CreditApp:
    """The assembled service: HTTP API, rules, Credit Score Service client and SQLite."""

    def __init__(self, settings: Settings) -> None:
        self.repository = SqliteApplicationRepository(settings.db_path)
        client = HttpCreditScoreClient(settings.credit_service_url, settings.credit_timeout)
        service = ApplicationService(client, self.repository)
        self._server = create_server(service, settings.host, settings.port)
        self._thread = Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        self._running = False

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> "CreditApp":
        self._thread.start()
        self._running = True
        return self

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self._server.shutdown()
        self._server.server_close()

    def serve_forever(self) -> None:
        try:
            self._server.serve_forever()
        finally:
            self._server.server_close()


def main() -> None:
    app = CreditApp(Settings.from_env())
    print(f"Listening on {app.url}", flush=True)
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
