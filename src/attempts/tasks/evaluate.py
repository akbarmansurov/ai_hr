import asyncio
from typing import Any, cast
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import CursorResult, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import selectinload

from celery_tasks.main import local_async_session
from celery_tasks.types import typed_shared_task
from loggers import get_logger
from src.attempts.enums import AttemptStatus, Decision
from src.attempts.models import Answer, Attempt
from src.attempts.prompts import (
    ANSWER_EVALUATION_SYSTEM_PROMPT,
    INJECTION_PATTERNS,
    SUMMARY_SYSTEM_PROMPT,
    build_answer_evaluation_prompt,
    build_summary_prompt,
)
from src.attempts.schemas import AIAnswerEvalution, AISummary
from src.core.ai.factory import AIClientFactory
from src.core.ai.service import AIService
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.errors.exceptions import InfrastructureException
from src.core.utils.coroutine_runner import execute_coroutine_sync
from src.exams.models import Exam
from src.main.config import config
from src.questions.enums import CategoryType
from src.questions.models import Question

logger = get_logger(__name__)


@typed_shared_task(
    name="evaluate_attempt",
    bind=True,
    autoretry_for=(InfrastructureException,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
)
def evaluate_attempt(self: Any, attempt_id: str) -> str:
    return execute_coroutine_sync(coroutine=_evaluate_attempt(attempt_id))


async def _evaluate_attempt(attempt_id: str) -> str:
    attempt = await _load_and_claim(attempt_id)
    if attempt is None:
        return f"attempt {attempt_id} skipped"

    ai_service = AIService(client=AIClientFactory.create(config.ai.AI_PROVIDER))

    try:
        scored = await _score_all_answers(ai_service, attempt)
        summary = await _generate_summary(ai_service, attempt, scored)
        technical_score, soft_score, total_score, decision = _compute_result(
            scored, attempt.exam
        )
        await _persist_results(
            attempt_id=attempt.id,
            scored=scored,
            technical_score=technical_score,
            soft_score=soft_score,
            total_score=total_score,
            decision=decision,
            summary=summary,
        )

    except InfrastructureException:
        raise

    except ValidationError:
        logger.exception("AI response schema invalid for %s", attempt_id)
        await _mark_failed(attempt.id, reason="ai_invalid_response")
        return f"attempt {attempt_id} failed: invalid AI response"

    except (IntegrityError, SQLAlchemyError) as exc:
        logger.exception("DB error evaluating attempt %s: %s", attempt_id, exc)
        await _mark_failed(attempt.id, reason=str(exc)[:500])
        return f"attempt {attempt_id} failed: db error"

    logger.info(
        "attempt %s evaluated: tech=%.1f soft=%.1f total=%.1f decision=%s",
        attempt_id,
        technical_score,
        soft_score,
        total_score,
        decision,
    )
    return f"attempt {attempt_id} evaluated"


async def _load_and_claim(attempt_id: str) -> Attempt | None:
    async with local_async_session() as session:
        uow: ApplicationUnitOfWork[RepositoryProtocol] = ApplicationUnitOfWork(session)
        async with uow:
            attempt = await uow.attempts.get_single(
                uow.session,
                eager=[
                    selectinload(Attempt.answers)
                    .selectinload(Answer.question)
                    .selectinload(Question.category),
                    selectinload(Attempt.exam),
                ],
                id=attempt_id,
            )
            if attempt is None:
                logger.warning("attempt %s not found", attempt_id)
                return None

            stmt = (
                update(Attempt)
                .where(
                    Attempt.id == attempt.id,
                    Attempt.status.in_(
                        [AttemptStatus.SUBMITTED, AttemptStatus.EVALUATING]
                    ),
                )
                .values(status=AttemptStatus.EVALUATING)
                .execution_options(synchronize_session=False)
            )
            result = cast(CursorResult[Any], await uow.session.execute(stmt))
            if result.rowcount == 0:
                logger.info(
                    "attempt %s not in SUBMITTED (status=%s), skipping",
                    attempt_id,
                    attempt.status,
                )
                return None

            await uow.commit()
            return attempt


async def _score_all_answers(
    ai_service: AIService, attempt: Attempt
) -> list[tuple[Answer, int]]:
    async def score_one(ans: Answer) -> tuple[Answer, int]:
        if not ans.text or not ans.text.strip():
            return ans, 0

        if INJECTION_PATTERNS.search(ans.text):
            logger.warning("Possible prompt injection in answer %s", ans.id)
            return ans, 0

        raw = await ai_service.generate_json(
            prompt=build_answer_evaluation_prompt(
                position_name=attempt.exam.position_name,
                question_text=ans.question.text,
                difficulty=ans.question.difficulty,
                candidate_answer=ans.text,
            ),
            system_prompt=ANSWER_EVALUATION_SYSTEM_PROMPT,
            schema=AIAnswerEvalution.model_json_schema(),
            temperature=0.2,
        )
        return ans, AIAnswerEvalution.model_validate(raw).score

    return list(await asyncio.gather(*(score_one(a) for a in attempt.answers)))


async def _generate_summary(
    ai_service: AIService,
    attempt: Attempt,
    scored: list[tuple[Answer, int]],
) -> str:
    payload = [
        {
            "question": ans.question.text,
            "answer": ans.text,
            "score": score,
            "category_type": ans.question.category.category_type.value,
        }
        for ans, score in scored
        if ans.text and ans.text.strip()
    ]
    if not payload:
        return "Nomzod birorta ham savolga javob bermadi."

    raw = await ai_service.generate_json(
        prompt=build_summary_prompt(
            position_name=attempt.exam.position_name,
            evaluated_answers=payload,
        ),
        system_prompt=SUMMARY_SYSTEM_PROMPT,
        schema=AISummary.model_json_schema(),
        temperature=0.4,
    )
    return AISummary.model_validate(raw).summary


def _compute_result(
    scored: list[tuple[Answer, int]],
    exam: Exam,
) -> tuple[float, float, float, Decision]:
    tech = [
        s
        for a, s in scored
        if a.question.category.category_type == CategoryType.TECHNICAL
    ]
    soft = [
        s
        for a, s in scored
        if a.question.category.category_type == CategoryType.SOFT_SKILLS
    ]

    technical_score = sum(tech) / len(tech) if tech else 0.0
    soft_score = sum(soft) / len(soft) if soft else 0.0

    tech_w = float(exam.technical_weight)
    soft_w = float(exam.soft_weight)

    if tech and soft:
        total_score = technical_score * tech_w + soft_score * soft_w
    elif tech:
        total_score = technical_score
    elif soft:
        total_score = soft_score
    else:
        total_score = 0.0

    if total_score >= exam.pass_threshold:
        decision = Decision.ACCEPT
    else:
        decision = Decision.REJECT

    return technical_score, soft_score, total_score, decision


async def _persist_results(
    *,
    attempt_id: UUID,
    scored: list[tuple[Answer, int]],
    technical_score: float,
    soft_score: float,
    total_score: float,
    decision: Decision,
    summary: str,
) -> None:
    async with local_async_session() as session:
        uow: ApplicationUnitOfWork[RepositoryProtocol] = ApplicationUnitOfWork(session)
        async with uow:
            for ans, score in scored:
                await uow.answers.update(
                    uow.session, data={"ai_score": score}, id=ans.id
                )
            await uow.attempts.update(
                uow.session,
                data={
                    "technical_score": round(technical_score, 2),
                    "soft_score": round(soft_score, 2),
                    "total_score": round(total_score, 2),
                    "decision": decision,
                    "reason": summary,
                    "status": AttemptStatus.EVALUATED,
                },
                id=attempt_id,
            )
            await uow.test_logs.create(
                uow.session,
                data={"attempt_id": attempt_id, "event": "evaluated"},
            )
            await uow.commit()


async def _mark_failed(attempt_id: UUID, *, reason: str) -> None:
    try:
        async with local_async_session() as session:
            uow: ApplicationUnitOfWork[RepositoryProtocol] = ApplicationUnitOfWork(
                session
            )
            async with uow:
                await uow.attempts.update(
                    uow.session,
                    data={"status": AttemptStatus.FAILED, "reason": reason[:500]},
                    id=attempt_id,
                )
                await uow.test_logs.create(
                    uow.session,
                    data={
                        "attempt_id": attempt_id,
                        "event": "evaluation_failed",
                        "payload": reason[:500],
                    },
                )
                await uow.commit()
    except Exception as exc:
        logger.exception("failed to mark %s as FAILED: %s", attempt_id, exc)
