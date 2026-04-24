from uuid import UUID

from fastapi import Depends

from src.attempts.enums import AttemptStatus
from src.attempts.schemas import SubmitAnswerRequest, SubmitAnswerResponse
from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import (
    InstanceNotFoundException,
    InstanceProcessingException,
)
from src.core.utils.datetime_utils import get_utc_now


class SaveAnswerUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(
        self, attempt_id: UUID, payload: SubmitAnswerRequest
    ) -> SubmitAnswerResponse:
        async with self.uow as uow:
            attempt = await uow.attempts.get_single(session=uow.session, id=attempt_id)
            if not attempt:
                raise InstanceNotFoundException("Attempt not found")

            if attempt.status != AttemptStatus.IN_PROGRESS:
                raise InstanceProcessingException(
                    f"Cannot save answer for attempt with status {attempt.status}"
                )

            now = get_utc_now()
            if attempt.deadline_at and now > attempt.deadline_at:
                await uow.attempts.update(
                    session=uow.session,
                    data={
                        "status": AttemptStatus.EXPIRED,
                        "finished_at": now,
                    },
                    id=attempt.id,
                )
                await uow.test_logs.create(
                    session=uow.session,
                    data={
                        "attempt_id": attempt.id,
                        "event": "expired",
                        "actor": "system",
                    },
                )

                await uow.commit()
                raise InstanceProcessingException("Attempt has expired")

            answer = await uow.answers.get_single(
                session=uow.session,
                attempt_id=attempt.id,
                question_id=payload.question_id,
            )
            if not answer:
                raise InstanceNotFoundException(
                    "Answer slot not found, question is not part of this attempt"
                )

            await uow.answers.update(
                session=uow.session,
                data={
                    "text": payload.text,
                    "submitted_at": now,
                },
                id=answer.id,
            )

            await uow.test_logs.create(
                session=uow.session,
                data={
                    "attempt_id": attempt.id,
                    "event": "answer_saved",
                    "actor": str(attempt.candidate_id),
                    "payload": str(payload.question_id),
                },
            )
            await uow.commit()
            return SubmitAnswerResponse(success=True)


def get_save_answer_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> SaveAnswerUseCase:
    return SaveAnswerUseCase(uow=uow)
