import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    credit_service_url: str
    db_path: str
    host: str = "127.0.0.1"
    port: int = 8080
    credit_timeout: float = 2.0

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> "Settings":
        raise NotImplementedError


class CreditApp:
    """The assembled service: HTTP API, rules, Credit Score Service client and SQLite."""

    def __init__(self, settings: Settings) -> None:
        raise NotImplementedError

    @property
    def url(self) -> str:
        raise NotImplementedError

    def start(self) -> "CreditApp":
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError
