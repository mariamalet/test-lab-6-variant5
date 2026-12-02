from .models import Application, CreditReport, Reason

MIN_AGE = 21
MAX_AGE = 65
MIN_MONTHLY_INCOME = 30_000
MAX_AMOUNT_TO_INCOME = 12
MIN_CREDIT_SCORE = 600


def check_age(age: int) -> list[Reason]:
    if not MIN_AGE <= age <= MAX_AGE:
        return [Reason.AGE_OUT_OF_RANGE]
    return []


def check_income(monthly_income: int) -> list[Reason]:
    if monthly_income < MIN_MONTHLY_INCOME:
        return [Reason.INCOME_TOO_LOW]
    return []


def check_amount(amount: int, monthly_income: int) -> list[Reason]:
    if amount <= 0:
        return [Reason.INVALID_AMOUNT]
    if amount > monthly_income * MAX_AMOUNT_TO_INCOME:
        return [Reason.AMOUNT_TOO_HIGH]
    return []


def check_credit(credit_score: int, has_overdue_debt: bool) -> list[Reason]:
    reasons = []
    if credit_score < MIN_CREDIT_SCORE:
        reasons.append(Reason.LOW_CREDIT_SCORE)
    if has_overdue_debt:
        reasons.append(Reason.OVERDUE_DEBT)
    return reasons


def collect_reasons(application: Application, report: CreditReport) -> tuple[Reason, ...]:
    """Run every rule and return all rejection reasons in a fixed order."""
    return (
        *check_age(application.age),
        *check_income(application.monthly_income),
        *check_amount(application.amount, application.monthly_income),
        *check_credit(report.credit_score, report.has_overdue_debt),
    )
