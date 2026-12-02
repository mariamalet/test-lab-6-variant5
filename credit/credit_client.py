from typing import Protocol

from .models import CreditReport


class CreditScoreClient(Protocol):
    def get_report(self, applicant_id: str) -> CreditReport:
        """Return the credit score and overdue debt flag of the applicant."""
        ...


class HttpCreditScoreClient:
    def __init__(self, base_url: str, timeout: float = 2.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def get_report(self, applicant_id: str) -> CreditReport:
        raise NotImplementedError
