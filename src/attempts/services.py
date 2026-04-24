from src.attempts.models import Attempt
from src.attempts.repositories import AttemptRepository
from src.attempts.schemas import AttemptViewModel, CreateAttemptModel
from src.core.services import BaseService


class AttemptService(
    BaseService[Attempt, CreateAttemptModel, AttemptRepository, AttemptViewModel]
):
    def __init__(
        self,
        repository: AttemptRepository,
    ):
        super().__init__(repository, response_schema=AttemptViewModel)
