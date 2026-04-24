from src.questions.repositories import QuestionCategoryRepository, QuestionRepository
from src.questions.services import QuestionCategoryService, QuestionService


def get_question_repository() -> QuestionRepository:
    return QuestionRepository()


def get_category_repository() -> QuestionCategoryRepository:
    return QuestionCategoryRepository()


def get_question_service() -> QuestionService:
    return QuestionService(repository=get_question_repository())


def get_category_service() -> QuestionCategoryService:
    return QuestionCategoryService(repository=get_category_repository())
