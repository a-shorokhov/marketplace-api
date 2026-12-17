from fastapi import APIRouter, Depends

from schemas.users import CreateUserRequest, UpdateUserRequest, UserResponse
from services.users import UserService


router = APIRouter(tags=["users"])


@router.post("/users", status_code=201, response_model=UserResponse)
def create_user(
    raw_user: CreateUserRequest,
    service: UserService = Depends(),
):
    return service.create_user(raw_user)


@router.get("/users", response_model=dict[int, UserResponse])
def get_users(
    service: UserService = Depends(),
):
    return service.get_all_users()


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    service: UserService = Depends(),
):
    return service.get_user_by_id(user_id)


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    upd_data: UpdateUserRequest,
    service: UserService = Depends(),
):
    return service.edit_user(user_id, upd_data)


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    service: UserService = Depends(),
):
    return service.delete_user(user_id)
