from enum import StrEnum


class CategoryType(StrEnum):
    TECHNICAL = "technical"
    SOFT_SKILLS = "soft_skills"

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls.__members__.values()}
