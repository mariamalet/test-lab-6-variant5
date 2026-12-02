from http.server import ThreadingHTTPServer

from .service import ApplicationService

EVALUATE_PATH = "/applications/evaluate"


def create_server(
    service: ApplicationService, host: str = "127.0.0.1", port: int = 8080
) -> ThreadingHTTPServer:
    raise NotImplementedError
