"""
This module centralizes the imports for all models to ensure that
relationships between them are properly registered and work seamlessly.
It serves as an entry point for the application's ORM to recognize and manage
table relationships effectively.
"""

# Import all models here

from src.attempts.models import Answer as Answer, Attempt as Attempt, TestLog as TestLog
from src.exams.models import Exam as Exam, ExamRule as ExamRule
from src.questions.models import (
    Question as Question,
    QuestionCategory as QuestionCategory,
)
from src.user.models import User as User
