from .credit_client import CreditScoreClient
from .models import Application, Decision, Evaluation, EvaluationRecord
from .repository import ApplicationRepository
from .rules import check_age, check_amount, check_credit, check_income


class ApplicationService:
    def __init__(
        self, credit_client: CreditScoreClient, repository: ApplicationRepository
    ) -> None:
        self._credit_client = credit_client
        self._repository = repository

    def evaluate(self, application: Application) -> Evaluation:
        report = self._credit_client.get_report(application.applicant_id)
        reasons = (
            *check_age(application.age),
            *check_income(application.monthly_income),
            *check_amount(application.amount, application.monthly_income),
            *check_credit(report.credit_score, report.has_overdue_debt),
        )
        decision = Decision.REJECTED if reasons else Decision.APPROVED
        evaluation = Evaluation(decision, reasons)
        self._repository.save(EvaluationRecord(application, report, evaluation))
        return evaluation
