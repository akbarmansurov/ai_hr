from loggers import get_logger
from src.attempts.models import Answer, Attempt, TestLog
from src.core.database.repositories import BaseRepository, SoftDeleteRepository

logger = get_logger(__name__)


class AttemptRepository(SoftDeleteRepository[Attempt]):

    model = Attempt


class AnswerRepository(BaseRepository[Answer]):

    model = Answer


class TestLogRepository(BaseRepository[TestLog]):

    model = TestLog
