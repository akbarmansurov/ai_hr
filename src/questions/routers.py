from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_session
from src.core.pagination import PaginatedResponse, PaginationParams
from src.questions.dependencies import get_category_service, get_question_service
from src.questions.schemas import (
    CreateQuestionCategoryModel,
    CreateQuestionModel,
    CreateQuestionRequest,
    QuestionCategoryViewModel,
    QuestionFilterParams,
    QuestionViewModel,
    UpdateQuestionModel,
)
from src.questions.services import QuestionCategoryService, QuestionService
from src.user.auth.permissions.checker import require_permission
from src.user.auth.permissions.enum import Permission
from src.user.models import User

router = APIRouter()


@router.post(
    "/categories",
    summary="Create a question category.",
    description=(
        "Creates a new question category used to group questions.\n\n"
        "**Request body:**\n"
        "- name: Unique category name (e.g. 'Python', 'Communication').\n"
        "- category_type: TECHNICAL or SOFT_SKILLS — determines how scores are "
        "aggregated in the final report.\n\n"
        "**Business logic:**\n"
        "- Category name must be unique — duplicate names return 409.\n"
        "- category_type drives weighted scoring: technical questions use "
        "technical_weight, soft_skills use soft_weight.\n"
    ),
    status_code=status.HTTP_201_CREATED,
    response_model=QuestionCategoryViewModel,
    responses={
        status.HTTP_201_CREATED: {"description": "Category created successfully."},
        status.HTTP_409_CONFLICT: {
            "description": "Category with this name already exists."
        },
    },
)
async def create_category(
    data: CreateQuestionCategoryModel,
    current_user: User = Depends(require_permission(Permission.CREATE_CATEGORY)),
    session: AsyncSession = Depends(get_session),
    service: QuestionCategoryService = Depends(get_category_service),
) -> QuestionCategoryViewModel:
    category = await service.create(session=session, data=data)
    return QuestionCategoryViewModel.model_validate(category)


@router.get(
    "/categories",
    summary="List all question categories.",
    description=(
        "Returns a paginated list of question categories.\n\n"
        "**Query parameters:**\n"
        "- page / size: Pagination controls.\n\n"
        "**Notes:**\n"
        "- Soft-deleted categories are excluded automatically.\n"
        "- Results are ordered by creation date (newest first).\n"
    ),
    response_model=PaginatedResponse[QuestionCategoryViewModel],
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of categories."},
    },
)
async def get_categories_list(
    current_user: User = Depends(require_permission(Permission.VIEW_CATEGORY)),
    session: AsyncSession = Depends(get_session),
    service: QuestionCategoryService = Depends(get_category_service),
    pagination: PaginationParams = Depends(),
) -> PaginatedResponse[QuestionCategoryViewModel]:
    return await service.get_paginated_list(session=session, pagination=pagination)


@router.post(
    "",
    summary="Create an open-ended question.",
    description=(
        "Adds a new open-ended question to the question bank.\n\n"
        "**Request body:**\n"
        "- text: The question text presented to the candidate.\n"
        "- category_id: UUID of an existing QuestionCategory.\n"
        "- difficulty: Integer 1–5 (validated at Pydantic and DB level).\n\n"
        "**Business logic:**\n"
        "- created_by_id is set automatically from the authenticated user.\n"
    ),
    response_model=QuestionViewModel,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "Question created successfully."},
    },
)
async def create_question(
    data: CreateQuestionRequest,
    current_user: User = Depends(require_permission(Permission.CREATE_QUESTION)),
    session: AsyncSession = Depends(get_session),
    service: QuestionService = Depends(get_question_service),
) -> QuestionViewModel:
    internal = CreateQuestionModel(**data.model_dump(), created_by_id=current_user.id)
    question = await service.create(session=session, data=internal)
    return QuestionViewModel.model_validate(question)


@router.get(
    "",
    summary="List questions with optional filters.",
    description=(
        "Returns a paginated list of questions from the bank.\n\n"
        "**Query parameters:**\n"
        "- page / size: Pagination controls.\n"
        "- category_id: Optional UUID — filter by category.\n"
        "- difficulty: Optional integer 1–5 — filter by difficulty level.\n\n"
        "**Notes:**\n"
        "- Soft-deleted questions are excluded automatically.\n"
        "- Results are ordered by creation date (newest first).\n"
        "- Filters are combined with AND logic.\n"
    ),
    response_model=PaginatedResponse[QuestionViewModel],
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of questions."},
    },
)
async def get_questions_list(
    current_user: User = Depends(require_permission(Permission.VIEW_QUESTION)),
    session: AsyncSession = Depends(get_session),
    service: QuestionService = Depends(get_question_service),
    pagination: PaginationParams = Depends(),
    filters: QuestionFilterParams = Depends(),
) -> PaginatedResponse[QuestionViewModel]:
    return await service.get_paginated_list(
        session=session, pagination=pagination, **filters.to_filters()
    )


@router.get(
    "/{question_id}",
    summary="Get a single question by ID.",
    description=(
        "Retrieves full question details including text and metadata.\n\n"
        "**Path parameters:**\n"
        "- question_id: UUID of the target question.\n\n"
        "**Notes:**\n"
        "- Returns 404 if the question does not exist or is soft-deleted.\n"
    ),
    response_model=QuestionViewModel,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Question retrieved successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Question not found."},
    },
)
async def get_question(
    question_id: UUID,
    current_user: User = Depends(require_permission(Permission.VIEW_QUESTION)),
    session: AsyncSession = Depends(get_session),
    service: QuestionService = Depends(get_question_service),
) -> QuestionViewModel:
    question = await service.get_single_or_404(session=session, id=question_id)
    return QuestionViewModel.model_validate(question)


@router.patch(
    "/{question_id}",
    summary="Partially update a question.",
    description=(
        "Updates one or more fields of an existing question.\n\n"
        "**Path parameters:**\n"
        "- question_id: UUID of the question to update.\n\n"
        "**Request body (all fields optional):**\n"
        "- text: Updated question text.\n"
        "- difficulty: New difficulty level (1–5).\n\n"
        "**Business logic:**\n"
        "- Only provided fields are updated (partial update via exclude_unset).\n"
        "- category_id is immutable — cannot be changed after creation.\n"
    ),
    response_model=QuestionViewModel,
    responses={
        status.HTTP_200_OK: {"description": "Question updated successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Question not found."},
    },
)
async def update_question(
    question_id: UUID,
    data: UpdateQuestionModel,
    current_user: User = Depends(require_permission(Permission.EDIT_QUESTION)),
    session: AsyncSession = Depends(get_session),
    service: QuestionService = Depends(get_question_service),
) -> QuestionViewModel:
    question = await service.update_or_404(session=session, id=question_id, data=data)
    return QuestionViewModel.model_validate(question)


@router.delete(
    "/{question_id}",
    summary="Delete a question.",
    description=(
        "Marks the question as deleted (soft delete).\n\n"
        "**Path parameters:**\n"
        "- question_id: UUID of the question to delete.\n\n"
        "**Notes:**\n"
        "- Returns 404 if the question does not exist or is already deleted.\n"
        "- Does not remove data physically — sets is_deleted=True.\n"
        "- Questions already used in exam attempts remain in history.\n"
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Question deleted successfully."},
        status.HTTP_404_NOT_FOUND: {"description": "Question not found."},
    },
)
async def delete_question(
    question_id: UUID,
    current_user: User = Depends(require_permission(Permission.DELETE_QUESTION)),
    session: AsyncSession = Depends(get_session),
    service: QuestionService = Depends(get_question_service),
) -> None:
    await service.delete_or_404(session=session, id=question_id)
