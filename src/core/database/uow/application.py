from typing import Any, cast

from sqlalchemy.ext.asyncio import AsyncSession

from src.attempts.repositories import (
    AnswerRepository,
    AttemptRepository,
    TestLogRepository,
)
from src.core.database.repositories import BaseRepository
from src.core.database.uow.abstract import R, RepositoryProtocol
from src.core.database.uow.sqlalchemy import RepositoryInstance, SQLAlchemyUnitOfWork
from src.exams.repositories import ExamRepository, ExamRuleRepository
from src.questions.repositories import QuestionCategoryRepository, QuestionRepository
from src.user.repositories import UserRepository


class ApplicationUnitOfWork(SQLAlchemyUnitOfWork[R]):
    """
    Application-specific Unit of Work implementation.

    This class extends SQLAlchemyUnitOfWork and provides repository factory methods
    for all repositories used in the application.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize the ApplicationUnitOfWork with a SQLAlchemy session.

        Args:
            session: The SQLAlchemy AsyncSession to use for database operations
        """
        super().__init__(session)
        self._repositories: dict[type[BaseRepository[Any]], BaseRepository[Any]] = {}

    def _get_repository(
        self, repository_type: type[RepositoryInstance]
    ) -> RepositoryInstance:
        """
        Get or create a repository of the specified type.

        This method implements a caching mechanism for repositories
        to avoid creating multiple instances of the same repository.

        Args:
            repository_type: The repository class to get or create

        Returns:
            An instance of the specified repository type
        """
        if repository_type not in self._repositories:
            self._repositories[repository_type] = repository_type()

        return cast(RepositoryInstance, self._repositories[repository_type])

    @property
    def users(self) -> UserRepository:
        """
        Get the UserRepository.

        Returns:
            UserRepository: The user repository
        """
        return self._get_repository(UserRepository)

    @property
    def questions(self) -> QuestionRepository:
        """
        Get the QuestionRepository.

        Returns:
            QuestionRepository: The question repository
        """
        return self._get_repository(QuestionRepository)

    @property
    def categories(self) -> QuestionCategoryRepository:
        """
        Get the QuestionCategoryRepository.

        Returns:
            QuestionCategoryRepository: The question category repository
        """
        return self._get_repository(QuestionCategoryRepository)

    @property
    def attempts(self) -> AttemptRepository:
        """
        Get the AttemptRepository.

        Returns:
            AttemptRepository: The attempt repository
        """
        return self._get_repository(AttemptRepository)

    @property
    def test_logs(self) -> TestLogRepository:
        """
        Get the TestLogRepository.

        Returns:
            TestLogRepository: The lest log repository
        """
        return self._get_repository(TestLogRepository)

    @property
    def answers(self) -> AnswerRepository:
        """
        Get the AnswerRepository.

        Returns:
            AnswerRepository: The answer repository
        """
        return self._get_repository(AnswerRepository)

    @property
    def exams(self) -> ExamRepository:
        """
        Get the ExamRepository.

        Returns:
            ExamRepository: The exam repository
        """
        return self._get_repository(ExamRepository)

    @property
    def exam_rules(self) -> ExamRuleRepository:
        """
        Get the ExamRuleRepository.

        Returns:
            ExamRuleRepository: The exam rule repository
        """
        return self._get_repository(ExamRuleRepository)

    # Add more repository properties as needed


async def get_uow(session: AsyncSession) -> ApplicationUnitOfWork[RepositoryProtocol]:
    """
    Dependency injection function to get an ApplicationUnitOfWork instance.
    This DI assumes the AsyncSession has already been created and is injected here.
    This DI can be used as a dependency in tasks etc.

    Args:
        session: The SQLAlchemy AsyncSession to use for database operations

    Returns:
        ApplicationUnitOfWork: The UnitOfWork instance
    """
    return ApplicationUnitOfWork(session)
