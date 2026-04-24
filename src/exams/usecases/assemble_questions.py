from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import selectinload

from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import InstanceNotFoundException
from src.exams.models import Exam
from src.questions.schemas import QuestionViewModel


class AssembleQuestionsUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(self, exam_id: UUID) -> list[QuestionViewModel]:
        async with self.uow as uow:
            exam = await uow.exams.get_single(
                session=uow.session, eager=[selectinload(Exam.rules)], id=exam_id
            )
            if not exam:
                raise InstanceNotFoundException("Exam not found")

            all_questions: list[QuestionViewModel] = []
            exclude_ids: list[UUID] = []

            for rule in exam.rules:
                picked = await uow.questions.pick_random(
                    session=uow.session,
                    category_id=rule.category_id,
                    difficulty=rule.difficulty,
                    count=rule.count,
                    exclude_ids=exclude_ids,
                )
                if len(picked) < rule.count:
                    raise InstanceNotFoundException(
                        f"Not enough questions: need {rule.count}, "
                        f"found {len(picked)} for category={rule.category_id}, "
                        f"difficulty={rule.difficulty}"
                    )
                validated = [QuestionViewModel.model_validate(q) for q in picked]
                all_questions.extend(validated)
                exclude_ids.extend([q.id for q in validated])

            return all_questions


def get_assemble_questions_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> AssembleQuestionsUseCase:
    return AssembleQuestionsUseCase(uow=uow)
