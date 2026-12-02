from threading import Thread
from unittest import TestCase

from credit.api import EVALUATE_PATH, create_server
from credit.credit_client import HttpCreditScoreClient
from credit.models import (
    Application,
    CreditReport,
    Decision,
    Evaluation,
    EvaluationRecord,
    Reason,
)
from credit.repository import InMemoryApplicationRepository
from credit.service import ApplicationService
from tests.helpers import post_json
from tests.stubs import StubCreditServer


def application_body(
    age: int, monthly_income: int, amount: int, applicant_id: str = "user-123"
) -> dict:
    return {
        "applicantId": applicant_id,
        "age": age,
        "monthlyIncome": monthly_income,
        "amount": amount,
    }


class EvaluateApiTests(TestCase):
    def setUp(self) -> None:
        self.stub = StubCreditServer().start()
        self.addCleanup(self.stub.stop)

        self.repository = InMemoryApplicationRepository()
        client = HttpCreditScoreClient(self.stub.url, timeout=0.3)
        server = create_server(ApplicationService(client, self.repository), port=0)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        host, port = server.server_address[:2]
        self.url = f"http://{host}:{port}{EVALUATE_PATH}"

    def test_a1_valid_application_is_approved_and_saved(self) -> None:
        self.stub.reply(credit_score=600, has_overdue_debt=False)

        status, body = post_json(self.url, application_body(21, 30_000, 360_000))

        self.assertEqual(status, 200)
        self.assertEqual(body, {"decision": "APPROVED", "reasons": []})
        self.assertEqual(len(self.stub.requests), 1)
        self.assertEqual(
            self.repository.list_records(),
            [
                EvaluationRecord(
                    Application("user-123", 21, 30_000, 360_000),
                    CreditReport("user-123", 600, False),
                    Evaluation(Decision.APPROVED, ()),
                )
            ],
        )

    def test_a2_unavailable_credit_service_returns_503_without_decision(self) -> None:
        cases = [
            ("timeout", lambda: self.stub.delay(1.0)),
            ("server error", lambda: self.stub.reply_json({"error": "boom"}, status=500)),
            ("foreign report", lambda: self.stub.reply(700, False, applicant_id="user-456")),
        ]
        for name, configure in cases:
            with self.subTest(name):
                self.stub.reply(credit_score=700, has_overdue_debt=False)
                configure()

                status, body = post_json(self.url, application_body(30, 50_000, 300_000))

                self.assertEqual(status, 503)
                self.assertEqual(body, {"error": "CREDIT_SERVICE_UNAVAILABLE"})
                self.assertEqual(self.repository.list_records(), [])
                self.stub.delay(0)

    def test_a3_overdue_debt_rejects_application(self) -> None:
        self.stub.reply(credit_score=700, has_overdue_debt=True)

        status, body = post_json(self.url, application_body(30, 50_000, 300_000))

        self.assertEqual(status, 200)
        self.assertEqual(body, {"decision": "REJECTED", "reasons": ["OVERDUE_DEBT"]})
        self.assertEqual(self.stub.requests[0].path, "/credit-scores/user-123")
        [record] = self.repository.list_records()
        self.assertEqual(record.evaluation.reasons, (Reason.OVERDUE_DEBT,))

    def test_a4_all_failed_rules_are_reported_in_order(self) -> None:
        self.stub.reply(credit_score=599, has_overdue_debt=True)

        status, body = post_json(self.url, application_body(20, 29_000, 348_001))

        self.assertEqual(status, 200)
        self.assertEqual(
            body,
            {
                "decision": "REJECTED",
                "reasons": [
                    "AGE_OUT_OF_RANGE",
                    "INCOME_TOO_LOW",
                    "AMOUNT_TOO_HIGH",
                    "LOW_CREDIT_SCORE",
                    "OVERDUE_DEBT",
                ],
            },
        )

    def test_invalid_request_returns_400_without_calling_credit_service(self) -> None:
        bodies = [
            b"not json",
            [],
            {"applicantId": "user-123", "age": 30, "monthlyIncome": 50_000},
            {**application_body(30, 50_000, 300_000), "applicantId": ""},
            {**application_body(30, 50_000, 300_000), "age": "30"},
            {**application_body(30, 50_000, 300_000), "amount": 1.5},
            {**application_body(30, 50_000, 300_000), "monthlyIncome": True},
        ]
        for body in bodies:
            with self.subTest(body=body):
                status, response = post_json(self.url, body)

                self.assertEqual(status, 400)
                self.assertEqual(response["error"], "INVALID_REQUEST")

        self.assertEqual(self.stub.requests, [])
        self.assertEqual(self.repository.list_records(), [])

    def test_unknown_path_returns_404(self) -> None:
        status, body = post_json(self.url.replace(EVALUATE_PATH, "/unknown"), {})

        self.assertEqual(status, 404)
        self.assertEqual(body, {"error": "NOT_FOUND"})
