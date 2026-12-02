from .models import Reason

MIN_AGE = 21
MAX_AGE = 65
MIN_MONTHLY_INCOME = 30_000
MAX_AMOUNT_TO_INCOME = 12
MIN_CREDIT_SCORE = 600


def check_age(age: int) -> list[Reason]:
    raise NotImplementedError


def check_income(monthly_income: int) -> list[Reason]:
    raise NotImplementedError


def check_amount(amount: int, monthly_income: int) -> list[Reason]:
    raise NotImplementedError


def check_credit(credit_score: int, has_overdue_debt: bool) -> list[Reason]:
    raise NotImplementedError
