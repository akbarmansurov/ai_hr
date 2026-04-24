from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import field_validator, model_validator

from src.core.schemas import Base


class CreateExamRuleModel(Base):
    category_id: UUID
    difficulty: int
    count: int

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: int) -> int:
        if v not in range(1, 6):
            raise ValueError("difficulty must be 1..5")
        return v

    @field_validator("count")
    @classmethod
    def check_count(cls, v: int) -> int:
        if v < 1:
            raise ValueError("count must be >= 1")
        return v


class CreateExamRequest(Base):
    title: str
    position_name: str
    time_limit_minutes: int
    technical_weight: Decimal = Decimal("0.60")
    soft_weight: Decimal = Decimal("0.40")
    pass_threshold: int = 60
    rules: list[CreateExamRuleModel]

    @model_validator(mode="after")
    def check_weights_sum(self) -> "CreateExamRequest":
        if self.technical_weight + self.soft_weight != Decimal("1.00"):
            raise ValueError("technical_weight + soft_weight must equal 1.0")
        return self

    @field_validator("time_limit_minutes")
    @classmethod
    def check_time_limit(cls, v: int) -> int:
        if v not in (20, 30):
            raise ValueError("time_limit_minutes must be 20 or 30")
        return v

    @field_validator("pass_threshold")
    @classmethod
    def check_threshold(cls, v: int) -> int:
        if not 0 <= v <= 100:
            raise ValueError("pass_threshold must be 0..100")
        return v


class CreateExamModel(CreateExamRequest):
    created_by_id: UUID


class ExamRuleViewModel(Base):
    id: UUID
    exam_id: UUID
    category_id: UUID
    difficulty: int
    count: int


class ExamViewModel(Base):
    id: UUID
    title: str
    position_name: str
    time_limit_minutes: int
    technical_weight: Decimal
    soft_weight: Decimal
    pass_threshold: int
    rules: list[ExamRuleViewModel] = []


class ExamFilterParams(Base):
    position_name: str | None = None

    def to_filters(self) -> dict[str, Any]:
        return {k: v for k, v in self.model_dump().items() if v is not None}
