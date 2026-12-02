from .credit_client import CreditScoreClient
from .models import Application, Evaluation
from .repository import ApplicationRepository


class ApplicationService:
    def __init__(
        self, credit_client: CreditScoreClient, repository: ApplicationRepository
    ) -> None:
        self._credit_client = credit_client
        self._repository = repository

    def evaluate(self, application: Application) -> Evaluation:
        raise NotImplementedError
