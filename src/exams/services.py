from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors.exceptions import InstanceNotFoundException
from src.core.services import BaseService
from src.exams.models import Exam
from src.exams.repositories import ExamRepository
from src.exams.schemas import CreateExamModel, ExamViewModel


class ExamService(BaseService[Exam, CreateExamModel, ExamRepository, ExamViewModel]):
    def __init__(
        self,
        repository: ExamRepository,
    ):
        super().__init__(repository, response_schema=ExamViewModel)

    async def delete_or_404(self, session: AsyncSession, **filters: Any) -> None:
        result = await self.repository.delete(session=session, commit=True, **filters)
        if not result:
            raise InstanceNotFoundException(message="Exam not found")
