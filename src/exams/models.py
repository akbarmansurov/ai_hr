from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    UUID as PG_UUID,
    CheckConstraint,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import Base
from src.core.database.mixins import (
    SoftDeleteMixin,
    TimestampMixin,
    UUIDIDMixin,
)

if TYPE_CHECKING:
    from src.questions.models import QuestionCategory


class Exam(Base, UUIDIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "exams"
    __table_args__ = (
        CheckConstraint("time_limit_minutes IN (20, 30)", name="ck_exams_time_limit"),
        CheckConstraint("pass_threshold BETWEEN 0 AND 100", name="ck_exams_threshold"),
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    position_name: Mapped[str] = mapped_column(String(200), nullable=False)
    time_limit_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    technical_weight: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False, default=Decimal("0.60")
    )
    soft_weight: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False, default=Decimal("0.40")
    )
    pass_threshold: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=60
    )
    created_by_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    rules: Mapped[list["ExamRule"]] = relationship(
        back_populates="exam", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Exam(id={self.id}, title={self.title!r})>"


class ExamRule(Base, UUIDIDMixin):
    __tablename__ = "exam_rules"

    exam_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("exams.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("question_categories.id"), nullable=False
    )
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    count: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    exam: Mapped["Exam"] = relationship(back_populates="rules")
    category: Mapped["QuestionCategory"] = relationship()

    def __repr__(self) -> str:
        return f"<ExamRule(id={self.id}, exam_id={self.exam_id}, count={self.count})>"
