from dataclasses import dataclass
from enum import Enum


class Decision(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Reason(str, Enum):
    AGE_OUT_OF_RANGE = "AGE_OUT_OF_RANGE"
    INCOME_TOO_LOW = "INCOME_TOO_LOW"
    INVALID_AMOUNT = "INVALID_AMOUNT"
    AMOUNT_TOO_HIGH = "AMOUNT_TOO_HIGH"
    LOW_CREDIT_SCORE = "LOW_CREDIT_SCORE"
    OVERDUE_DEBT = "OVERDUE_DEBT"


@dataclass(frozen=True)
class Application:
    applicant_id: str
    age: int
    monthly_income: int
    amount: int


@dataclass(frozen=True)
class CreditReport:
    applicant_id: str
    credit_score: int
    has_overdue_debt: bool


@dataclass(frozen=True)
class Evaluation:
    decision: Decision
    reasons: tuple[Reason, ...]


@dataclass(frozen=True)
class EvaluationRecord:
    application: Application
    report: CreditReport
    evaluation: Evaluation
