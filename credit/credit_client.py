import json
from http.client import HTTPException
from typing import Any, Protocol
from urllib.parse import quote
from urllib.request import Request, urlopen

from .errors import CreditServiceUnavailableError, InvalidCreditResponseError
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
        url = f"{self._base_url}/credit-scores/{quote(applicant_id, safe='')}"
        request = Request(url, method="GET", headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=self._timeout) as response:
                payload = json.load(response)
        except (OSError, HTTPException, ValueError) as error:
            raise CreditServiceUnavailableError(
                f"Credit Score Service did not answer for {applicant_id}"
            ) from error
        return parse_report(payload, applicant_id)


def parse_report(payload: Any, expected_applicant_id: str) -> CreditReport:
    if not isinstance(payload, dict):
        raise InvalidCreditResponseError("The response must be a JSON object.")

    applicant_id = payload.get("applicantId")
    credit_score = payload.get("creditScore")
    has_overdue_debt = payload.get("hasOverdueDebt")

    if applicant_id != expected_applicant_id:
        raise InvalidCreditResponseError(
            f"Expected a report for {expected_applicant_id}, got {applicant_id!r}."
        )
    if not isinstance(credit_score, int) or isinstance(credit_score, bool):
        raise InvalidCreditResponseError("creditScore must be an integer.")
    if not isinstance(has_overdue_debt, bool):
        raise InvalidCreditResponseError("hasOverdueDebt must be a boolean.")

    return CreditReport(applicant_id, credit_score, has_overdue_debt)
