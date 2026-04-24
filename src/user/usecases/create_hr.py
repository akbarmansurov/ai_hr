from fastapi import Depends

from src.core.database.session import get_unit_of_work
from src.core.database.uow import ApplicationUnitOfWork, RepositoryProtocol
from src.core.utils.security import hash_password
from src.user.enums import UserRole
from src.user.schemas import CreateHRRequest, UserProfileViewModel


class CreateHRUseCase:
    def __init__(self, uow: ApplicationUnitOfWork[RepositoryProtocol]) -> None:
        self.uow = uow

    async def execute(self, payload: CreateHRRequest) -> UserProfileViewModel:
        async with self.uow as uow:
            user = await uow.users.create(
                session=uow.session,
                data={
                    "first_name": payload.first_name,
                    "last_name": payload.last_name,
                    "email": payload.email,
                    "username": payload.username,
                    "phone_number": payload.phone_number,
                    "password_hash": hash_password(payload.password),
                    "role": UserRole.HR,
                    "is_verified": True,
                    "is_active": True,
                },
            )
            await uow.commit()
            return UserProfileViewModel.model_validate(user)


def get_create_hr_use_case(
    uow: ApplicationUnitOfWork[RepositoryProtocol] = Depends(get_unit_of_work),
) -> CreateHRUseCase:
    return CreateHRUseCase(uow=uow)
