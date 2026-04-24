from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from celery_tasks.main import local_async_session
from celery_tasks.types import typed_shared_task
from loggers import get_logger
from src.attempts.enums import AttemptStatus
from src.attempts.models import Attempt
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.utils.coroutine_runner import execute_coroutine_sync
from src.core.utils.datetime_utils import get_utc_now

logger = get_logger(__name__)


@typed_shared_task(name="expire_overdue_attempts")
def expire_overdue_attempts() -> str:
    result = execute_coroutine_sync(coroutine=_expire_overdue_attempts())
    return f"expired {result} overdue attempts"


async def _expire_overdue_attempts() -> int:
    now = get_utc_now()

    async with local_async_session() as session:
        uow: ApplicationUnitOfWork[RepositoryProtocol] = ApplicationUnitOfWork(session)
        try:
            async with uow:
                stmt = select(Attempt).where(
                    Attempt.status == AttemptStatus.IN_PROGRESS,
                    Attempt.deadline_at < now,
                    Attempt.is_deleted.is_(False),
                )
                overdue = (await uow.session.execute(stmt)).scalars().all()
                if not overdue:
                    return 0

                for attempt in overdue:
                    await uow.attempts.update(
                        uow.session,
                        data={
                            "status": AttemptStatus.EXPIRED,
                            "finished_at": now,
                        },
                        id=attempt.id,
                    )
                    await uow.test_logs.create(
                        uow.session,
                        data={
                            "attempt_id": attempt.id,
                            "event": "expired",
                            "actor": "system",
                        },
                    )

                await uow.commit()
                logger.info("expired %d overdue attempts", len(overdue))
                return len(overdue)

        except (IntegrityError, SQLAlchemyError) as exc:
            logger.exception("expire overdue failed: %s", exc)
            return 0
