import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from threading import Lock
from typing import Protocol

from .models import (
    Application,
    CreditReport,
    Decision,
    Evaluation,
    EvaluationRecord,
    Reason,
)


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


class SqliteApplicationRepository:
    """Stores evaluated applications in the evaluations table of a SQLite file."""

    def __init__(self, path: str) -> None:
        self._path = path
        with self._connect() as connection:
            connection.execute(CREATE_TABLE)

    def save(self, record: EvaluationRecord) -> None:
        application, report, evaluation = record.application, record.report, record.evaluation
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO evaluations (
                    applicant_id, age, monthly_income, amount,
                    credit_score, has_overdue_debt, decision, reasons
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    application.applicant_id,
                    application.age,
                    application.monthly_income,
                    application.amount,
                    report.credit_score,
                    report.has_overdue_debt,
                    evaluation.decision.value,
                    json.dumps([reason.value for reason in evaluation.reasons]),
                ),
            )

    def list_records(self) -> list[EvaluationRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT applicant_id, age, monthly_income, amount,
                       credit_score, has_overdue_debt, decision, reasons
                FROM evaluations ORDER BY id
                """
            ).fetchall()
        return [_row_to_record(row) for row in rows]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self._path)) as connection, connection:
            yield connection


CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    applicant_id TEXT NOT NULL,
    age INTEGER NOT NULL,
    monthly_income INTEGER NOT NULL,
    amount INTEGER NOT NULL,
    credit_score INTEGER NOT NULL,
    has_overdue_debt INTEGER NOT NULL,
    decision TEXT NOT NULL,
    reasons TEXT NOT NULL
)
"""


def _row_to_record(row: tuple) -> EvaluationRecord:
    applicant_id, age, monthly_income, amount, credit_score, overdue, decision, reasons = row
    return EvaluationRecord(
        Application(applicant_id, age, monthly_income, amount),
        CreditReport(applicant_id, credit_score, bool(overdue)),
        Evaluation(
            Decision(decision), tuple(Reason(reason) for reason in json.loads(reasons))
        ),
    )
