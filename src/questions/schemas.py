from typing import Any
from uuid import UUID

from pydantic import field_validator

from src.core.schemas import Base
from src.questions.enums import CategoryType


class CreateQuestionCategoryModel(Base):
    name: str
    category_type: CategoryType


class CreateQuestionRequest(Base):
    text: str
    category_id: UUID
    difficulty: int

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: int) -> int:
        if v not in range(1, 6):
            raise ValueError("difficulty must be 1..5")
        return v


class CreateQuestionModel(CreateQuestionRequest):
    created_by_id: UUID


class QuestionViewModel(Base):
    id: UUID
    text: str
    category_id: UUID
    difficulty: int


class QuestionCategoryViewModel(Base):
    id: UUID
    name: str
    category_type: CategoryType


class UpdateQuestionModel(Base):
    text: str | None = None
    difficulty: int | None = None

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: int | None) -> int | None:
        if v is not None and v not in range(1, 6):
            raise ValueError("difficulty must be 1..5")
        return v


class QuestionFilterParams(Base):
    category_id: UUID | None = None
    difficulty: int | None = None

    def to_filters(self) -> dict[str, Any]:
        return {k: v for k, v in self.model_dump().items() if v is not None}


class PickQuestionsRequest(Base):
    category_id: UUID
    difficulty: int
    count: int
    exclude_ids: list[UUID] | None = None
