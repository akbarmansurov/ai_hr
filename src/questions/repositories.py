from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from loggers import get_logger
from src.core.database.repositories import SoftDeleteRepository
from src.questions.models import Question, QuestionCategory

logger = get_logger(__name__)


class QuestionRepository(SoftDeleteRepository[Question]):

    model = Question

    async def pick_random(
        self,
        session: AsyncSession,
        category_id: UUID,
        difficulty: int,
        count: int,
        exclude_ids: list[UUID] | None = None,
    ) -> list[Question]:
        query = (
            select(Question)
            .where(
                Question.category_id == category_id,
                Question.difficulty == difficulty,
                Question.is_deleted.is_(False),
            )
            .order_by(func.random())
            .limit(count)
        )
        if exclude_ids:
            query = query.where(Question.id.notin_(exclude_ids))

        result = await session.execute(query)
        return list(result.scalars().all())


class QuestionCategoryRepository(SoftDeleteRepository[QuestionCategory]):

    model = QuestionCategory
