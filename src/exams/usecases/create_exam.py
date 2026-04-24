from uuid import UUID

from fastapi import Depends

from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.exams.schemas import CreateExamModel, CreateExamRequest, ExamViewModel


class CreateExamUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(
        self, payload: CreateExamRequest, actor_id: UUID
    ) -> ExamViewModel:
        data = CreateExamModel(**payload.model_dump(), created_by_id=actor_id)
        async with self.uow as uow:
            rules_data = data.rules
            exam_data = data.model_dump(exclude={"rules"})

            exam = await uow.exams.create(session=uow.session, data=exam_data)
            await uow.session.flush()

            for rule in rules_data:
                await uow.exam_rules.create(
                    session=uow.session, data={**rule.model_dump(), "exam_id": exam.id}
                )

            await uow.session.refresh(exam, ["rules"])
            await uow.commit()
            return ExamViewModel.model_validate(exam)


def get_create_exam_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> CreateExamUseCase:
    return CreateExamUseCase(uow=uow)
