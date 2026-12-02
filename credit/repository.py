from threading import Lock
from typing import Protocol

from .models import EvaluationRecord


class ApplicationRepository(Protocol):
    def save(self, record: EvaluationRecord) -> None:
        ...

    def list_records(self) -> list[EvaluationRecord]:
        """Return saved records in the order they were saved."""
        ...


class InMemoryApplicationRepository:
    def __init__(self) -> None:
        self._records: list[EvaluationRecord] = []
        self._lock = Lock()

    def save(self, record: EvaluationRecord) -> None:
        with self._lock:
            self._records.append(record)

    def list_records(self) -> list[EvaluationRecord]:
        with self._lock:
            return list(self._records)
