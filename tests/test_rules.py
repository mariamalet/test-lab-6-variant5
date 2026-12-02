from unittest import TestCase

from credit.models import Reason
from credit.rules import check_age, check_amount, check_credit, check_income


class CreditRuleTests(TestCase):
    def test_u1_age_limits_are_inclusive(self) -> None:
        cases = [
            (20, [Reason.AGE_OUT_OF_RANGE]),
            (21, []),
            (65, []),
            (66, [Reason.AGE_OUT_OF_RANGE]),
        ]
        for age, expected in cases:
            with self.subTest(age=age):
                self.assertEqual(check_age(age), expected)

    def test_u2_minimum_income_is_inclusive(self) -> None:
        cases = [(29_999, [Reason.INCOME_TOO_LOW]), (30_000, [])]
        for monthly_income, expected in cases:
            with self.subTest(monthly_income=monthly_income):
                self.assertEqual(check_income(monthly_income), expected)

    def test_u3_amount_must_be_positive(self) -> None:
        cases = [(-1, [Reason.INVALID_AMOUNT]), (0, [Reason.INVALID_AMOUNT]), (1, [])]
        for amount, expected in cases:
            with self.subTest(amount=amount):
                self.assertEqual(check_amount(amount, monthly_income=30_000), expected)

    def test_u3_amount_is_limited_by_twelve_monthly_incomes(self) -> None:
        cases = [
            (360_000, 30_000, []),
            (360_001, 30_000, [Reason.AMOUNT_TOO_HIGH]),
            (348_001, 29_000, [Reason.AMOUNT_TOO_HIGH]),
        ]
        for amount, monthly_income, expected in cases:
            with self.subTest(amount=amount, monthly_income=monthly_income):
                self.assertEqual(check_amount(amount, monthly_income), expected)

    def test_u4_credit_score_threshold(self) -> None:
        cases = [(599, [Reason.LOW_CREDIT_SCORE]), (600, [])]
        for credit_score, expected in cases:
            with self.subTest(credit_score=credit_score):
                self.assertEqual(check_credit(credit_score, has_overdue_debt=False), expected)

    def test_u4_overdue_debt_rejects_with_any_score(self) -> None:
        cases = [
            (599, [Reason.LOW_CREDIT_SCORE, Reason.OVERDUE_DEBT]),
            (600, [Reason.OVERDUE_DEBT]),
            (850, [Reason.OVERDUE_DEBT]),
        ]
        for credit_score, expected in cases:
            with self.subTest(credit_score=credit_score):
                self.assertEqual(check_credit(credit_score, has_overdue_debt=True), expected)
