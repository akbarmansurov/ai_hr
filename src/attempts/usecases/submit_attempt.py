from typing import cast
from uuid import UUID

from fastapi import Depends

from celery_tasks.types import CeleryTask
from src.attempts.enums import AttemptStatus
from src.attempts.schemas import SubmitAttemptResponse
from src.attempts.tasks.evaluate import evaluate_attempt
from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import (
    InstanceNotFoundException,
    InstanceProcessingException,
)
from src.core.utils.datetime_utils import get_utc_now


class SubmitAttemptUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(self, attempt_id: UUID) -> SubmitAttemptResponse:
        async with self.uow as uow:
            attempt = await uow.attempts.get_single(session=uow.session, id=attempt_id)
            if not attempt:
                raise InstanceNotFoundException("Attempt not found")

            if attempt.status != AttemptStatus.IN_PROGRESS:
                raise InstanceProcessingException(
                    f"Cannot submit attempt with status {attempt.status}"
                )

            now = get_utc_now()
            await uow.attempts.update(
                session=uow.session,
                data={
                    "status": AttemptStatus.SUBMITTED,
                    "finished_at": now,
                },
                id=attempt.id,
            )

            await uow.test_logs.create(
                session=uow.session,
                data={
                    "attempt_id": attempt.id,
                    "event": "submitted",
                    "actor": str(attempt.candidate_id),
                },
            )

            await uow.commit()

            task = cast(CeleryTask, evaluate_attempt)
            task.delay(str(attempt.id))

            return SubmitAttemptResponse(success=True, submitted_at=now)


def get_submit_attempt_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> SubmitAttemptUseCase:
    return SubmitAttemptUseCase(uow=uow)
