from datetime import timedelta
from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import selectinload

from src.attempts.enums import AttemptStatus
from src.attempts.schemas import CandidateQuestionViewModel, StartAttemptResponse
from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import (
    InstanceNotFoundException,
    InstanceProcessingException,
)
from src.core.utils.datetime_utils import get_utc_now
from src.exams.models import Exam


class StartAttemptUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(self, token: str, candidate_id: UUID) -> StartAttemptResponse:
        async with self.uow as uow:
            attempt = await uow.attempts.get_single(session=uow.session, token=token)
            if not attempt:
                raise InstanceNotFoundException("Attempt not found")
            if attempt.status != AttemptStatus.PENDING:
                raise InstanceProcessingException(
                    f"Cannot start attempt with status {attempt.status}"
                )

            exam = await uow.exams.get_single(
                session=uow.session,
                eager=[selectinload(Exam.rules)],
                id=attempt.exam_id,
            )
            if not exam:
                raise InstanceNotFoundException("Exam not found")

            all_questions: list[CandidateQuestionViewModel] = []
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
                    raise InstanceProcessingException(
                        f"Not enough questions: need {rule.count}, "
                        f"found {len(picked)} for category={rule.category_id}, "
                        f"difficulty={rule.difficulty}"
                    )
                for q in picked:
                    exclude_ids.append(q.id)
                    all_questions.append(CandidateQuestionViewModel.model_validate(q))

            for item in all_questions:
                await uow.answers.create(
                    session=uow.session,
                    data={"attempt_id": attempt.id, "question_id": item.id, "text": ""},
                )

            now = get_utc_now()
            deadline = now + timedelta(minutes=exam.time_limit_minutes)

            await uow.attempts.update(
                session=uow.session,
                data={
                    "candidate_id": candidate_id,
                    "status": AttemptStatus.IN_PROGRESS,
                    "started_at": now,
                    "deadline_at": deadline,
                },
                id=attempt.id,
            )

            await uow.test_logs.create(
                session=uow.session,
                data={
                    "attempt_id": attempt.id,
                    "event": "started",
                    "actor": str(candidate_id),
                },
            )

            await uow.commit()
            return StartAttemptResponse(
                attempt_id=attempt.id, deadline_at=deadline, questions=all_questions
            )


def get_start_attempt_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> StartAttemptUseCase:
    return StartAttemptUseCase(uow=uow)
