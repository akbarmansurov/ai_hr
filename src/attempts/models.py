from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    UUID as PG_UUID,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.attempts.enums import AttemptStatus, Decision
from src.core.database.base import Base
from src.core.database.mixins import (
    SoftDeleteMixin,
    TimestampMixin,
    UUIDIDMixin,
)

if TYPE_CHECKING:
    from src.exams.models import Exam
    from src.questions.models import Question
    from src.user.models import User


class Attempt(Base, UUIDIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "attempts"

    candidate_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    candidate_name: Mapped[str] = mapped_column(String(255), nullable=False)
    candidate_email: Mapped[str] = mapped_column(String(100), nullable=False)
    exam_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("exams.id"), nullable=False
    )
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    status: Mapped[AttemptStatus] = mapped_column(
        SQLEnum(AttemptStatus), nullable=False, default=AttemptStatus.PENDING
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deadline_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    technical_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    soft_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    total_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    decision: Mapped[Decision | None] = mapped_column(SQLEnum(Decision), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidate: Mapped["User | None"] = relationship(foreign_keys=[candidate_id])
    exam: Mapped["Exam"] = relationship()
    answers: Mapped[list["Answer"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )
    logs: Mapped[list["TestLog"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Attempt(id={self.id}, status={self.status!r})>"


class Answer(Base, UUIDIDMixin, TimestampMixin):
    __tablename__ = "answers"

    attempt_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("attempts.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ai_score: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)

    attempt: Mapped["Attempt"] = relationship(back_populates="answers")
    question: Mapped["Question"] = relationship()

    def __repr__(self) -> str:
        return f"<Answer(id={self.id}, attempt_id={self.attempt_id})>"


class TestLog(Base, UUIDIDMixin):
    __tablename__ = "test_logs"

    attempt_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("attempts.id"), nullable=False
    )
    event: Mapped[str] = mapped_column(String(50), nullable=False)
    actor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )

    attempt: Mapped["Attempt"] = relationship(back_populates="logs")

    def __repr__(self) -> str:
        return f"<TestLog(id={self.id}, event={self.event!r})>"
