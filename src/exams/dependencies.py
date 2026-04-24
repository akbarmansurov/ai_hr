from src.exams.repositories import ExamRepository
from src.exams.services import ExamService


def get_exam_repository() -> ExamRepository:
    return ExamRepository()


def get_exam_service() -> ExamService:
    return ExamService(repository=get_exam_repository())
