from .credit_client import CreditScoreClient
from .models import Application, Decision, Evaluation, EvaluationRecord
from .repository import ApplicationRepository
from .rules import collect_reasons


class ApplicationService:
    def __init__(
        self, credit_client: CreditScoreClient, repository: ApplicationRepository
    ) -> None:
        self._credit_client = credit_client
        self._repository = repository

    def evaluate(self, application: Application) -> Evaluation:
        report = self._credit_client.get_report(application.applicant_id)
        reasons = collect_reasons(application, report)
        decision = Decision.REJECTED if reasons else Decision.APPROVED
        evaluation = Evaluation(decision, reasons)
        self._repository.save(EvaluationRecord(application, report, evaluation))
        return evaluation
