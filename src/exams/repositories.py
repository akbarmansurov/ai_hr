from loggers import get_logger
from src.core.database.repositories import BaseRepository, SoftDeleteRepository
from src.exams.models import Exam, ExamRule

logger = get_logger(__name__)


class ExamRepository(SoftDeleteRepository[Exam]):

    model = Exam


class ExamRuleRepository(BaseRepository[ExamRule]):

    model = ExamRule
