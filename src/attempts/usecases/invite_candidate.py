import secrets
from typing import cast
from uuid import UUID

from fastapi import Depends
from starlette.datastructures import URL

from celery_tasks.types import CeleryTask
from src.attempts.enums import AttemptStatus
from src.attempts.schemas import AttemptViewModel, CreateAttemptModel, InviteRequest
from src.attempts.tasks.notify import send_invite_email
from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import (
    InstanceAlreadyExistsException,
    InstanceNotFoundException,
)


class InviteCandidateUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(
        self, payload: InviteRequest, actor_id: UUID, base_url: URL
    ) -> AttemptViewModel:
        async with self.uow as uow:
            exam = await uow.exams.get_single(session=uow.session, id=payload.exam_id)
            if not exam:
                raise InstanceNotFoundException("Exam not found")

            existing = await uow.attempts.get_single(
                session=uow.session,
                exam_id=payload.exam_id,
                candidate_email=payload.candidate_email,
                status=AttemptStatus.PENDING,
            )
            if existing:
                raise InstanceAlreadyExistsException(
                    "Invitation already sent for this email and exam"
                )

            token = secrets.token_urlsafe(48)
            attempt_data = CreateAttemptModel(
                exam_id=payload.exam_id,
                candidate_email=payload.candidate_email,
                candidate_name=payload.candidate_name,
                token=token,
            )
            attempt = await uow.attempts.create(
                session=uow.session, data=attempt_data.model_dump()
            )
            await uow.session.flush()

            await uow.test_logs.create(
                session=uow.session,
                data={
                    "attempt_id": attempt.id,
                    "event": "invited",
                    "actor": str(actor_id),
                    "payload": payload.candidate_email,
                },
            )
            await uow.session.refresh(attempt)
            await uow.commit()

            task = cast(CeleryTask, send_invite_email)
            task.delay(
                email=payload.candidate_email,
                candidate_name=payload.candidate_name,
                exam_title=exam.title,
                token=token,
                base_url=str(base_url),
            )

            return AttemptViewModel.model_validate(attempt)


def get_invite_candidate_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> InviteCandidateUseCase:
    return InviteCandidateUseCase(uow=uow)
