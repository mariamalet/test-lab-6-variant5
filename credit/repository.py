from typing import Protocol

from .models import EvaluationRecord


class ApplicationRepository(Protocol):
    def save(self, record: EvaluationRecord) -> None:
        ...

    def list_records(self) -> list[EvaluationRecord]:
        """Return saved records in the order they were saved."""
        ...


class InMemoryApplicationRepository:
    def save(self, record: EvaluationRecord) -> None:
        raise NotImplementedError

    def list_records(self) -> list[EvaluationRecord]:
        raise NotImplementedError
