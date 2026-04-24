from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    HR = "hr"
    CANDIDATE = "candidate"

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls.__members__.values()}
