from celery_tasks.types import typed_shared_task
from loggers import get_logger
from src.core.email_service.service import EmailService
from src.core.email_service.tasks import get_mailer
from src.core.utils.coroutine_runner import execute_coroutine_sync

logger = get_logger(__name__)


@typed_shared_task(name="send_invite_email")
def send_invite_email(
    email: str, candidate_name: str, exam_title: str, token: str, base_url: str
) -> None:
    execute_coroutine_sync(
        coroutine=_send_invite_email(
            email=email,
            candidate_name=candidate_name,
            exam_title=exam_title,
            token=token,
            base_url=base_url,
        )
    )


async def _send_invite_email(
    *, email: str, candidate_name: str, exam_title: str, token: str, base_url: str
) -> None:
    email_service = EmailService(get_mailer())
    link = f"{base_url}attempts/{token}/start"

    try:
        await email_service.send_template_email(
            subject="Testga taklif",
            recipients=email,
            template_name="invite_candidate.html",
            template_body={
                "title": "Testga taklif",
                "name": candidate_name,
                "exam_title": exam_title,
                "link": link,
            },
        )
        logger.info("Invite email sent to %s", email)
    except Exception:
        logger.exception("Failed to send invite email to %s", email)
        raise
