from src.attempts.repositories import AttemptRepository
from src.attempts.services import AttemptService


def get_attempt_repository() -> AttemptRepository:
    return AttemptRepository()


def get_attempt_service() -> AttemptService:
    return AttemptService(repository=get_attempt_repository())
