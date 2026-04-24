from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from src.attempts.enums import AttemptStatus, Decision
from src.core.schemas import Base
from src.questions.enums import CategoryType


class InviteRequest(Base):
    exam_id: UUID
    candidate_email: EmailStr
    candidate_name: str


class CreateAttemptModel(Base):
    exam_id: UUID
    candidate_email: EmailStr
    candidate_name: str
    token: str
    status: AttemptStatus = AttemptStatus.PENDING


class AttemptViewModel(Base):
    id: UUID
    exam_id: UUID
    candidate_id: UUID | None = None
    token: str
    status: AttemptStatus
    started_at: datetime | None = None
    deadline_at: datetime | None = None
    finished_at: datetime | None = None
    technical_score: float | None = None
    soft_score: float | None = None
    total_score: float | None = None
    decision: Decision | None = None
    reason: str | None = None
    created_at: datetime


class StartAttemptRequest(Base):
    token: str


class CandidateQuestionViewModel(Base):
    id: UUID
    text: str
    category_id: UUID
    difficulty: int


class StartAttemptResponse(Base):
    attempt_id: UUID
    deadline_at: datetime
    questions: list[CandidateQuestionViewModel]


class SubmitAnswerRequest(Base):
    question_id: UUID
    text: str


class SubmitAnswerResponse(Base):
    success: bool


class SubmitAttemptResponse(Base):
    success: bool
    submitted_at: datetime


class AnswerDetailViewModel(Base):
    question_text: str
    answer_text: str
    ai_score: int | None = None
    category_type: CategoryType


class AttemptReportViewModel(Base):
    candidate_name: str
    position_name: str
    date: datetime
    technical_score: float
    soft_score: float
    total_score: float
    decision: Decision
    reason: str
    answers: list[AnswerDetailViewModel]


class AIAnswerEvalution(Base):
    score: int = Field(ge=0, le=100)


class AISummary(Base):
    summary: str
