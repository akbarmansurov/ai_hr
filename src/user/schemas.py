from uuid import UUID

from pydantic import EmailStr, Field, field_validator

from src.core.schemas import Base
from src.core.validations import (
    FULL_NAME_PATTERN,
    PHONE_NUMBER_MIN_LENGTH,
    PHONE_NUMBER_REGEX,
    USERNAME_VALIDATOR,
)
from src.user.enums import UserRole


class UserProfileViewModel(Base):
    id: UUID
    first_name: str
    last_name: str
    username: str
    role: UserRole
    email: EmailStr
    phone_number: str
    is_verified: bool


class UserSummaryViewModel(Base):
    id: UUID
    first_name: str
    last_name: str
    username: str


class UserSummaryWithContactsViewModel(Base):
    id: UUID
    full_name: str
    username: str
    email: EmailStr
    phone_number: str


class CreateHRRequest(Base):
    first_name: str
    last_name: str
    email: EmailStr
    username: str
    phone_number: str = Field(min_length=PHONE_NUMBER_MIN_LENGTH)
    password: str

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not FULL_NAME_PATTERN.match(value):
            raise ValueError("Name must contain latin letters and spaces only")
        return value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str) -> str:
        if not PHONE_NUMBER_REGEX.match(value):
            raise ValueError(
                "Phone number must contain only digits (optionally starting with '+') and be 5–20 characters long."
            )
        return value

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not USERNAME_VALIDATOR.match(value):
            raise ValueError(
                "Username must be from 4 to 60 symbols and contain alphanumeric characters, underscore, dash, and dot"
            )
        return value
