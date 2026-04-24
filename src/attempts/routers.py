from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.attempts.dependencies import get_attempt_service
from src.attempts.schemas import (
    AttemptReportViewModel,
    AttemptViewModel,
    InviteRequest,
    StartAttemptResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    SubmitAttemptResponse,
)
from src.attempts.services import AttemptService
from src.attempts.usecases.get_report import (
    GetAttemptReportUseCase,
    get_report_use_case,
)
from src.attempts.usecases.invite_candidate import (
    InviteCandidateUseCase,
    get_invite_candidate_use_case,
)
from src.attempts.usecases.save_answer import (
    SaveAnswerUseCase,
    get_save_answer_use_case,
)
from src.attempts.usecases.start_attempt import (
    StartAttemptUseCase,
    get_start_attempt_use_case,
)
from src.attempts.usecases.submit_attempt import (
    SubmitAttemptUseCase,
    get_submit_attempt_use_case,
)
from src.core.database.session import get_session
from src.user.auth.permissions.checker import require_permission
from src.user.auth.permissions.enum import Permission
from src.user.models import User

router = APIRouter()


@router.post(
    "",
    summary="Invite a candidate to take an exam.",
    description=(
        "Creates a new attempt for a candidate identified by email.\n\n"
        "**Request body:**\n"
        "- exam_id: UUID of the exam to assign.\n"
        "- candidate_email: Email address of the candidate.\n"
        "- candidate_name: Full name of the candidate (for the report).\n\n"
        "**Business logic:**\n"
        "- Validates that the exam exists.\n"
        "- Prevents duplicate invitations for the same email + exam pair.\n"
        "- Generates a unique URL-safe token for the candidate to start the test.\n"
        "- The candidate does not need to be registered in the system at this point.\n"
        "- candidate_id is bound later when the candidate starts the attempt.\n"
        "- Logs an 'invited' event in TestLog.\n"
    ),
    response_model=AttemptViewModel,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "Attempt created, invitation ready."},
        status.HTTP_404_NOT_FOUND: {"description": "Exam not found."},
        status.HTTP_409_CONFLICT: {
            "description": "Invitation already sent for this email and exam."
        },
    },
)
async def invite_candidate(
    request: Request,
    data: InviteRequest,
    current_user: User = Depends(require_permission(Permission.CREATE_ATTEMPT)),
    use_case: InviteCandidateUseCase = Depends(get_invite_candidate_use_case),
) -> AttemptViewModel:
    return await use_case.execute(
        payload=data, actor_id=current_user.id, base_url=request.base_url
    )


@router.post(
    "/{token}/start",
    summary="Start an exam attempt by token.",
    description=(
        "Candidate opens the invitation link to begin the test.\n\n"
        "**Path parameters:**\n"
        "- token: URL-safe token received in the invitation.\n\n"
        "**Business logic:**\n"
        "- Attempt must be in PENDING status — otherwise rejected.\n"
        "- Binds the authenticated candidate (candidate_id) to the attempt.\n"
        "- Transitions status to IN_PROGRESS.\n"
        "- Sets started_at and deadline_at based on exam time limit (20 or 30 min).\n"
        "- Assembles random questions from the bank according to exam rules.\n"
        "- Creates Answer records for each question.\n"
        "- Returns the question list and deadline — candidate sees questions only after start.\n"
        "- Logs a 'started' event in TestLog.\n"
    ),
    response_model=StartAttemptResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Attempt started, questions returned."},
        status.HTTP_404_NOT_FOUND: {"description": "Attempt or exam not found."},
        status.HTTP_400_BAD_REQUEST: {
            "description": "Attempt is not in PENDING status or not enough questions."
        },
    },
)
async def start_attempt(
    token: str,
    current_user: User = Depends(require_permission(Permission.START_ATTEMPT)),
    use_case: StartAttemptUseCase = Depends(get_start_attempt_use_case),
) -> StartAttemptResponse:
    return await use_case.execute(token=token, candidate_id=current_user.id)


@router.post(
    "/{attempt_id}/answers",
    summary="Save an answer for a question.",
    description=(
        "Saves or updates the candidate's answer for a specific question.\n\n"
        "**Path parameters:**\n"
        "- attempt_id: UUID of the active attempt.\n\n"
        "**Request body:**\n"
        "- question_id: UUID of the question being answered.\n"
        "- text: The candidate's free-text answer.\n\n"
        "**Business logic:**\n"
        "- Attempt must be IN_PROGRESS — otherwise rejected.\n"
        "- If the deadline has passed, the attempt is auto-expired and an error is returned.\n"
        "- The question must belong to this attempt (Answer record created at start).\n"
        "- Can be called multiple times — each call overwrites the previous answer.\n"
        "- Logs an 'answer_saved' event in TestLog.\n"
    ),
    response_model=SubmitAnswerResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Answer saved successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Attempt or answer slot not found."},
        status.HTTP_400_BAD_REQUEST: {
            "description": "Attempt is not in progress or has expired."
        },
    },
)
async def save_answer(
    attempt_id: UUID,
    data: SubmitAnswerRequest,
    current_user: User = Depends(require_permission(Permission.SUBMIT_ANSWER)),
    use_case: SaveAnswerUseCase = Depends(get_save_answer_use_case),
) -> SubmitAnswerResponse:
    return await use_case.execute(attempt_id=attempt_id, payload=data)


@router.post(
    "/{attempt_id}/submit",
    summary="Submit the attempt for AI evaluation.",
    description=(
        "Candidate finalizes the attempt — no further answers can be saved.\n\n"
        "**Path parameters:**\n"
        "- attempt_id: UUID of the attempt to submit.\n\n"
        "**Business logic:**\n"
        "- Attempt must be IN_PROGRESS — otherwise rejected.\n"
        "- Transitions status to SUBMITTED and sets finished_at.\n"
        "- Triggers an async Celery task to evaluate all answers via AI.\n"
        "- Logs a 'submitted' event in TestLog.\n"
    ),
    response_model=SubmitAttemptResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Attempt submitted for evaluation."},
        status.HTTP_404_NOT_FOUND: {"description": "Attempt not found."},
        status.HTTP_400_BAD_REQUEST: {"description": "Attempt is not in progress."},
    },
)
async def submit_attempt(
    attempt_id: UUID,
    current_user: User = Depends(require_permission(Permission.SUBMIT_ATTEMPT)),
    use_case: SubmitAttemptUseCase = Depends(get_submit_attempt_use_case),
) -> SubmitAttemptResponse:
    return await use_case.execute(attempt_id=attempt_id)


@router.get(
    "/{attempt_id}",
    summary="Get attempt status and details.",
    description=(
        "Returns the current state of an attempt including scores if evaluated.\n\n"
        "**Path parameters:**\n"
        "- attempt_id: UUID of the attempt.\n\n"
        "**Notes:**\n"
        "- Accessible by HR and Admin for monitoring progress.\n"
        "- Returns 404 if the attempt does not exist or is soft-deleted.\n"
    ),
    response_model=AttemptViewModel,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Attempt details returned."},
        status.HTTP_404_NOT_FOUND: {"description": "Attempt not found."},
    },
)
async def get_attempt(
    attempt_id: UUID,
    current_user: User = Depends(require_permission(Permission.VIEW_ATTEMPT)),
    session: AsyncSession = Depends(get_session),
    service: AttemptService = Depends(get_attempt_service),
) -> AttemptViewModel:
    attempt = await service.get_single_or_404(session=session, id=attempt_id)
    return AttemptViewModel.model_validate(attempt)


@router.get(
    "/{attempt_id}/report",
    summary="Get full evaluation report.",
    description=(
        "Returns the complete test result report as specified in the ТЗ.\n\n"
        "**Path parameters:**\n"
        "- attempt_id: UUID of the evaluated attempt.\n\n"
        "**Response includes:**\n"
        "- Candidate name and target position.\n"
        "- Technical score, soft skills score, and weighted total.\n"
        "- Final decision: ACCEPT / REJECT / BORDERLINE.\n"
        "- Reason for the decision.\n"
        "- Per-answer breakdown: question text, answer, AI score, and rationale.\n\n"
        "**Notes:**\n"
        "- Only available for attempts with status EVALUATED.\n"
        "- Returns 400 if the attempt has not been evaluated yet.\n"
    ),
    response_model=AttemptReportViewModel,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Evaluation report returned."},
        status.HTTP_404_NOT_FOUND: {"description": "Attempt not found."},
        status.HTTP_400_BAD_REQUEST: {
            "description": "Attempt has not been evaluated yet."
        },
    },
)
async def get_report(
    attempt_id: UUID,
    current_user: User = Depends(require_permission(Permission.VIEW_REPORT)),
    use_case: GetAttemptReportUseCase = Depends(get_report_use_case),
) -> AttemptReportViewModel:
    return await use_case.execute(attempt_id=attempt_id)
