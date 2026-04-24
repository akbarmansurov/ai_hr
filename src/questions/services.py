from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors.exceptions import (
    InstanceAlreadyExistsException,
    InstanceNotFoundException,
)
from src.core.services import BaseService
from src.questions.models import Question, QuestionCategory
from src.questions.repositories import QuestionCategoryRepository, QuestionRepository
from src.questions.schemas import (
    CreateQuestionCategoryModel,
    CreateQuestionModel,
    QuestionCategoryViewModel,
    QuestionViewModel,
    UpdateQuestionModel,
)


class QuestionService(
    BaseService[Question, CreateQuestionModel, QuestionRepository, QuestionViewModel]
):
    def __init__(
        self,
        repository: QuestionRepository,
    ) -> None:
        super().__init__(repository, response_schema=QuestionViewModel)

    async def update_or_404(
        self, session: AsyncSession, data: UpdateQuestionModel, **filters: Any
    ) -> Question:
        result = await self.repository.update(
            session=session,
            data=data.model_dump(exclude_unset=True),
            commit=True,
            **filters,
        )
        if not result:
            raise InstanceNotFoundException(message="Question not found")
        return result

    async def delete_or_404(self, session: AsyncSession, **filters: Any) -> None:
        result = await self.repository.delete(session=session, commit=True, **filters)
        if not result:
            raise InstanceNotFoundException(message="Question not found")


class QuestionCategoryService(
    BaseService[
        QuestionCategory,
        CreateQuestionCategoryModel,
        QuestionCategoryRepository,
        QuestionCategoryViewModel,
    ]
):
    def __init__(
        self,
        repository: QuestionCategoryRepository,
    ) -> None:
        super().__init__(repository, response_schema=QuestionCategoryViewModel)

    async def create(
        self, session: AsyncSession, data: CreateQuestionCategoryModel
    ) -> QuestionCategory:
        existing = await self.repository.exists(session=session, name=data.name)
        if existing:
            raise InstanceAlreadyExistsException(
                message=f"Category '{data.name}' already exists"
            )
        return await super().create(session=session, data=data)
