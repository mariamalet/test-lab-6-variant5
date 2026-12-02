from unittest import TestCase

from credit.credit_client import HttpCreditScoreClient
from credit.errors import CreditServiceUnavailableError, InvalidCreditResponseError
from credit.models import CreditReport
from tests.stubs import StubCreditServer


class CreditScoreContractTests(TestCase):
    def setUp(self) -> None:
        self.stub = StubCreditServer().start()
        self.addCleanup(self.stub.stop)
        self.client = HttpCreditScoreClient(self.stub.url, timeout=0.5)

    def test_c1_request_uses_get_and_applicant_id_in_path(self) -> None:
        self.stub.reply(credit_score=600, has_overdue_debt=False)

        self.client.get_report("user-123")

        self.assertEqual(len(self.stub.requests), 1)
        request = self.stub.requests[0]
        self.assertEqual(request.method, "GET")
        self.assertEqual(request.path, "/credit-scores/user-123")
        self.assertEqual(request.headers.get("Accept"), "application/json")

    def test_c1_applicant_id_is_url_encoded(self) -> None:
        self.stub.reply(credit_score=600, has_overdue_debt=False)

        self.client.get_report("user 42/a")

        self.assertEqual(self.stub.requests[0].path, "/credit-scores/user%2042%2Fa")

    def test_c2_success_response_is_parsed(self) -> None:
        self.stub.reply(credit_score=600, has_overdue_debt=False)

        report = self.client.get_report("user-123")

        self.assertEqual(report, CreditReport("user-123", 600, False))

    def test_c2_response_without_required_fields_is_rejected(self) -> None:
        bodies = [
            {"creditScore": 600, "hasOverdueDebt": False},
            {"applicantId": "user-123", "hasOverdueDebt": False},
            {"applicantId": "user-123", "creditScore": 600},
            {"userId": "user-123", "creditScore": 600, "overdue": False},
            [],
        ]
        for body in bodies:
            with self.subTest(body=body):
                self.stub.reply_json(body)
                with self.assertRaises(InvalidCreditResponseError):
                    self.client.get_report("user-123")

    def test_c2_credit_score_must_be_an_integer(self) -> None:
        for credit_score in ["600", 600.5, True, None]:
            with self.subTest(credit_score=credit_score):
                self.stub.reply(credit_score=credit_score, has_overdue_debt=False)
                with self.assertRaises(InvalidCreditResponseError):
                    self.client.get_report("user-123")

    def test_c3_report_belongs_to_requested_applicant(self) -> None:
        self.stub.reply(credit_score=700, has_overdue_debt=False)

        report = self.client.get_report("user-123")

        self.assertEqual(report.applicant_id, "user-123")
        self.assertEqual(self.stub.requests[0].path, "/credit-scores/user-123")

    def test_c3_report_of_another_applicant_is_rejected(self) -> None:
        self.stub.reply(credit_score=700, has_overdue_debt=False, applicant_id="user-456")

        with self.assertRaises(InvalidCreditResponseError):
            self.client.get_report("user-123")

    def test_c4_overdue_flag_is_boolean(self) -> None:
        for has_overdue_debt in [True, False]:
            with self.subTest(has_overdue_debt=has_overdue_debt):
                self.stub.reply(credit_score=700, has_overdue_debt=has_overdue_debt)

                report = self.client.get_report("user-123")

                self.assertIs(report.has_overdue_debt, has_overdue_debt)

    def test_c4_non_boolean_overdue_flag_is_rejected(self) -> None:
        for has_overdue_debt in ["true", "false", 1, 0, None]:
            with self.subTest(has_overdue_debt=has_overdue_debt):
                self.stub.reply(credit_score=700, has_overdue_debt=has_overdue_debt)
                with self.assertRaises(InvalidCreditResponseError):
                    self.client.get_report("user-123")

    def test_errors_and_timeouts_mean_service_is_unavailable(self) -> None:
        cases = [
            ("server error", lambda: self.stub.reply_json({"error": "boom"}, status=500)),
            ("not found", lambda: self.stub.reply_json({"error": "unknown"}, status=404)),
            ("not json", lambda: self.stub.reply_raw("<html>oops</html>")),
            ("timeout", lambda: self.stub.delay(1.0)),
        ]
        for name, configure in cases:
            with self.subTest(name):
                self.stub.reply(credit_score=700, has_overdue_debt=False)
                configure()
                with self.assertRaises(CreditServiceUnavailableError):
                    self.client.get_report("user-123")
                self.stub.delay(0)

    def test_unreachable_service_is_unavailable(self) -> None:
        self.stub.stop()

        with self.assertRaises(CreditServiceUnavailableError):
            self.client.get_report("user-123")
