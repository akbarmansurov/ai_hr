from uuid import UUID

from sqlalchemy import (
    UUID as PG_UUID,
    CheckConstraint,
    Enum as SQLEnum,
    ForeignKey,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import Base
from src.core.database.mixins import (
    SoftDeleteMixin,
    TimestampMixin,
    UUIDIDMixin,
)
from src.questions.enums import CategoryType


class QuestionCategory(Base, UUIDIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "question_categories"

    name: Mapped[str] = mapped_column(String(100), unique=True)
    category_type: Mapped[CategoryType] = mapped_column(
        SQLEnum(CategoryType), nullable=False
    )

    questions: Mapped[list["Question"]] = relationship(back_populates="category")

    def __repr__(self) -> str:
        return f"<QuestionCategory(id={self.id}, name={self.name!r})>"


class Question(Base, UUIDIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_questions_difficulty"),
    )

    text: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("question_categories.id"), nullable=False
    )
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_by_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    category: Mapped["QuestionCategory"] = relationship(back_populates="questions")

    def __repr__(self) -> str:
        return f"<Question(id={self.id}, difficulty={self.difficulty})>"
