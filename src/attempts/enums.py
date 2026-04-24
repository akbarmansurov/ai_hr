from enum import StrEnum


class AttemptStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    EVALUATED = "evaluated"
    EXPIRED = "expired"
    EVALUATING = "evaluating"
    FAILED = "failed"


class Decision(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
