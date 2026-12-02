import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from credit.app import CreditApp, Settings
from tests.helpers import post_json
from tests.stubs import StubCreditServer

ALL_REASONS = [
    "AGE_OUT_OF_RANGE",
    "INCOME_TOO_LOW",
    "AMOUNT_TOO_HIGH",
    "LOW_CREDIT_SCORE",
    "OVERDUE_DEBT",
]


class CreditSystemTests(TestCase):
    def setUp(self) -> None:
        self.stub = StubCreditServer().start()
        self.addCleanup(self.stub.stop)

        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.db_path = str(Path(temp_dir.name) / "credit.sqlite3")
        self.settings = Settings(
            credit_service_url=self.stub.url,
            db_path=self.db_path,
            port=0,
            credit_timeout=0.3,
        )
        self.app = self.start_app()

    def start_app(self) -> CreditApp:
        app = CreditApp(self.settings).start()
        self.addCleanup(app.stop)
        return app

    def evaluate(self, app: CreditApp, **body) -> tuple[int, dict]:
        return post_json(f"{app.url}/applications/evaluate", body)

    def saved_rows(self) -> list[dict]:
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("SELECT * FROM evaluations ORDER BY id").fetchall()
        return [
            {**dict(row), "reasons": json.loads(row["reasons"])} for row in rows
        ]

    def test_s1_approved_application_is_saved_with_credit_data(self) -> None:
        self.stub.reply(credit_score=600, has_overdue_debt=False)

        status, body = self.evaluate(
            self.app, applicantId="user-1", age=21, monthlyIncome=30_000, amount=360_000
        )

        self.assertEqual(status, 200)
        self.assertEqual(body, {"decision": "APPROVED", "reasons": []})
        [row] = self.saved_rows()
        self.assertEqual(
            {key: value for key, value in row.items() if key != "id"},
            {
                "applicant_id": "user-1",
                "age": 21,
                "monthly_income": 30_000,
                "amount": 360_000,
                "credit_score": 600,
                "has_overdue_debt": 0,
                "decision": "APPROVED",
                "reasons": [],
            },
        )

    def test_s2_overdue_rejection_and_reason_are_saved(self) -> None:
        self.stub.reply(credit_score=700, has_overdue_debt=True)

        status, body = self.evaluate(
            self.app, applicantId="user-123", age=30, monthlyIncome=50_000, amount=300_000
        )

        self.assertEqual(status, 200)
        self.assertEqual(body, {"decision": "REJECTED", "reasons": ["OVERDUE_DEBT"]})
        [row] = self.saved_rows()
        self.assertEqual(row["credit_score"], 700)
        self.assertEqual(row["has_overdue_debt"], 1)
        self.assertEqual(row["decision"], "REJECTED")
        self.assertEqual(row["reasons"], ["OVERDUE_DEBT"])

    def test_s3_all_rejection_reasons_are_returned_and_saved(self) -> None:
        self.stub.reply(credit_score=599, has_overdue_debt=True)

        status, body = self.evaluate(
            self.app, applicantId="user-2", age=20, monthlyIncome=29_000, amount=348_001
        )

        self.assertEqual(status, 200)
        self.assertEqual(body, {"decision": "REJECTED", "reasons": ALL_REASONS})
        [row] = self.saved_rows()
        self.assertEqual(row["decision"], "REJECTED")
        self.assertEqual(row["reasons"], ALL_REASONS)

    def test_s4_same_application_gets_same_decision_after_restart(self) -> None:
        self.stub.reply(credit_score=599, has_overdue_debt=False)
        application = dict(applicantId="user-3", age=40, monthlyIncome=80_000, amount=500_000)

        first = self.evaluate(self.app, **application)
        second = self.evaluate(self.app, **application)
        self.app.stop()
        restarted = self.start_app()
        third = self.evaluate(restarted, **application)

        expected = (200, {"decision": "REJECTED", "reasons": ["LOW_CREDIT_SCORE"]})
        self.assertEqual([first, second, third], [expected] * 3)
        self.assertEqual(len(self.stub.requests), 3)
        rows = self.saved_rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({row["id"] for row in rows}), 3)
        self.assertEqual(
            {(row["decision"], tuple(row["reasons"])) for row in rows},
            {("REJECTED", ("LOW_CREDIT_SCORE",))},
        )
        self.assertEqual(len(restarted.repository.list_records()), 3)

    def test_unavailable_credit_service_saves_nothing(self) -> None:
        self.stub.delay(1.0)

        status, body = self.evaluate(
            self.app, applicantId="user-4", age=30, monthlyIncome=50_000, amount=300_000
        )

        self.assertEqual(status, 503)
        self.assertEqual(body, {"error": "CREDIT_SERVICE_UNAVAILABLE"})
        self.assertEqual(self.saved_rows(), [])

    def test_settings_are_read_from_environment(self) -> None:
        settings = Settings.from_env(
            {
                "CREDIT_SERVICE_URL": "http://credit.local",
                "DB_PATH": "/tmp/credit.sqlite3",
                "HOST": "0.0.0.0",
                "PORT": "9000",
                "CREDIT_TIMEOUT": "1.5",
            }
        )

        self.assertEqual(
            settings, Settings("http://credit.local", "/tmp/credit.sqlite3", "0.0.0.0", 9000, 1.5)
        )
        self.assertEqual(
            Settings.from_env({"CREDIT_SERVICE_URL": "http://credit.local"}),
            Settings("http://credit.local", "credit.sqlite3"),
        )
