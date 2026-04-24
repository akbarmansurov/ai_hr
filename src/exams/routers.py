from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.database.session import get_session
from src.core.pagination import PaginatedResponse, PaginationParams
from src.exams.dependencies import get_exam_service
from src.exams.models import Exam
from src.exams.schemas import CreateExamRequest, ExamFilterParams, ExamViewModel
from src.exams.services import ExamService
from src.exams.usecases.assemble_questions import (
    AssembleQuestionsUseCase,
    get_assemble_questions_use_case,
)
from src.exams.usecases.create_exam import CreateExamUseCase, get_create_exam_use_case
from src.questions.schemas import QuestionViewModel
from src.user.auth.permissions.checker import require_permission
from src.user.auth.permissions.enum import Permission
from src.user.models import User

router = APIRouter()


@router.post(
    "",
    summary="Create an exam with scoring rules.",
    description=(
        "Creates a new exam configuration with associated question-selection rules.\n\n"
        "**Request body:**\n"
        "- title: Human-readable exam name.\n"
        "- position_name: Target job position (free-form string).\n"
        "- time_limit_minutes: 20 or 30 — total time for the candidate.\n"
        "- technical_weight / soft_weight: Category score weights (default 0.60 / 0.40).\n"
        "- pass_threshold: Minimum total score to pass (0–100, default 60).\n"
        "- rules: List of {category_id, difficulty, count} — defines how many questions "
        "of each category/difficulty to include.\n\n"
        "**Business logic:**\n"
        "- Exam and all rules are created atomically inside a single transaction.\n"
        "- created_by_id is set automatically from the current user.\n"
        "- Weights and threshold are validated at both Pydantic and DB constraint level.\n"
    ),
    response_model=ExamViewModel,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "Exam created successfully."},
    },
)
async def create_exam(
    data: CreateExamRequest,
    current_user: User = Depends(require_permission(Permission.CREATE_EXAM)),
    use_case: CreateExamUseCase = Depends(get_create_exam_use_case),
) -> ExamViewModel:
    return await use_case.execute(payload=data, actor_id=current_user.id)


@router.get(
    "",
    summary="List exams with optional filters.",
    description=(
        "Returns a paginated list of exams.\n\n"
        "**Query parameters:**\n"
        "- page / size: Pagination controls.\n"
        "- position_name: Optional filter by target position.\n\n"
        "**Notes:**\n"
        "- Soft-deleted exams are excluded automatically.\n"
        "- Results are ordered by creation date (newest first).\n"
        "- Each exam includes its nested rules.\n"
    ),
    response_model=PaginatedResponse[ExamViewModel],
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of exams."},
    },
)
async def get_exams_list(
    current_user: User = Depends(require_permission(Permission.VIEW_EXAM)),
    session: AsyncSession = Depends(get_session),
    service: ExamService = Depends(get_exam_service),
    pagination: PaginationParams = Depends(),
    filters: ExamFilterParams = Depends(),
) -> PaginatedResponse[ExamViewModel]:
    return await service.get_paginated_list(
        session=session,
        pagination=pagination,
        eager=[selectinload(Exam.rules)],  # type: ignore[list-item]
        **filters.to_filters()
    )


@router.get(
    "/{exam_id}",
    summary="Get a single exam by ID.",
    description=(
        "Retrieves full exam configuration including all question-selection rules.\n\n"
        "**Path parameters:**\n"
        "- exam_id: UUID of the target exam.\n\n"
        "**Notes:**\n"
        "- Returns 404 if the exam does not exist or is soft-deleted.\n"
    ),
    response_model=ExamViewModel,
    responses={
        status.HTTP_200_OK: {"description": "Exam retrieved successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Exam not found."},
    },
)
async def get_exam(
    exam_id: UUID,
    current_user: User = Depends(require_permission(Permission.VIEW_EXAM)),
    session: AsyncSession = Depends(get_session),
    service: ExamService = Depends(get_exam_service),
) -> ExamViewModel:
    exam = await service.get_single_or_404(
        session=session, id=exam_id, eager=[selectinload(Exam.rules)]  # type: ignore[list-item]
    )
    return ExamViewModel.model_validate(exam)


@router.delete(
    "/{exam_id}",
    summary="Delete an exam.",
    description=(
        "Marks the exam as deleted. Associated rules are cascade-deleted.\n\n"
        "**Path parameters:**\n"
        "- exam_id: UUID of the exam to delete.\n\n"
        "**Notes:**\n"
        "- Returns 404 if the exam does not exist or is already deleted.\n"
        "- Does not remove data physically — sets is_deleted=True.\n"
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Exam deleted successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Exam not found."},
    },
)
async def delete_exam(
    exam_id: UUID,
    current_user: User = Depends(require_permission(Permission.DELETE_EXAM)),
    session: AsyncSession = Depends(get_session),
    service: ExamService = Depends(get_exam_service),
) -> None:
    await service.delete_or_404(session=session, id=exam_id)


@router.get(
    "/{exam_id}/questions",
    summary="Preview assembled questions for an exam.",
    description=(
        "Assembles a random set of questions based on the exam's rules.\n\n"
        "**Path parameters:**\n"
        "- exam_id: UUID of the exam.\n\n"
        "**Business logic:**\n"
        "- For each rule (category + difficulty + count), random questions are picked "
        "from the bank.\n"
        "- Questions are deduplicated across rules — no question appears twice.\n"
        "- If the bank does not have enough questions for any rule, returns 404 with "
        "a descriptive message.\n\n"
        "**Notes:**\n"
        "- This is a preview endpoint for HR — each call returns a different random set.\n"
        "- Does not create an attempt or persist anything.\n"
    ),
    response_model=list[QuestionViewModel],
    responses={
        status.HTTP_200_OK: {"description": "Questions assembled successfully."},
        status.HTTP_404_NOT_FOUND: {
            "description": "Exam not found or not enough questions in the bank."
        },
    },
)
async def preview_exam_questions(
    exam_id: UUID,
    current_user: User = Depends(require_permission(Permission.VIEW_EXAM)),
    use_case: AssembleQuestionsUseCase = Depends(get_assemble_questions_use_case),
) -> list[QuestionViewModel]:
    return await use_case.execute(exam_id=exam_id)
