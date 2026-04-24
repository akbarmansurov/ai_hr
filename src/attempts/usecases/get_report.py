from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import selectinload

from src.attempts.enums import AttemptStatus
from src.attempts.models import Answer, Attempt
from src.attempts.schemas import AnswerDetailViewModel, AttemptReportViewModel
from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import (
    InstanceNotFoundException,
    InstanceProcessingException,
)
from src.questions.models import Question


class GetAttemptReportUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(self, attempt_id: UUID) -> AttemptReportViewModel:
        async with self.uow as uow:
            attempt = await uow.attempts.get_single(
                session=uow.session,
                eager=[
                    selectinload(Attempt.answers)
                    .selectinload(Answer.question)
                    .selectinload(Question.category),
                    selectinload(Attempt.exam),
                ],
                id=attempt_id,
            )
            if not attempt:
                raise InstanceNotFoundException("Attempt not found")

            if attempt.status != AttemptStatus.EVALUATED:
                raise InstanceProcessingException("Attempt has not been evaluated yet")

            answers_detail = [
                AnswerDetailViewModel(
                    question_text=answer.question.text,
                    answer_text=answer.text,
                    ai_score=answer.ai_score,
                    category_type=answer.question.category.category_type,
                )
                for answer in attempt.answers
            ]

            return AttemptReportViewModel(
                candidate_name=attempt.candidate_name,
                position_name=attempt.exam.position_name,
                date=attempt.finished_at or attempt.created_at,
                technical_score=float(attempt.technical_score or 0),
                soft_score=float(attempt.soft_score or 0),
                total_score=float(attempt.total_score or 0),
                decision=attempt.decision,
                reason=attempt.reason or "",
                answers=answers_detail,
            )


def get_report_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> GetAttemptReportUseCase:
    return GetAttemptReportUseCase(uow=uow)
