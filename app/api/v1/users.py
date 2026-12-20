from fastapi import APIRouter, Depends, Query
from fastapi.security import OAuth2PasswordRequestForm

from core.depends import get_current_user, require_user_owner
from schemas.common import MessageResponse
from schemas.users import (
    CreateUserRequest,
    RefreshTokenRequest,
    Token,
    UpdateUserRequest,
    UserResponse,
)
from services.users import UserService


router = APIRouter(tags=["users"])


@router.post("/auth/register", status_code=201, response_model=UserResponse)
async def create_user(
    raw_user: CreateUserRequest,
    service: UserService = Depends(),
):
    return await service.create_user(raw_user)


@router.post("/auth/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: UserService = Depends(),
):
    return await service.login(
        form_data.username,
        form_data.password,
    )


@router.post("/auth/refresh", response_model=Token)
async def refresh_token(
    body: RefreshTokenRequest,
    service: UserService = Depends(),
):
    return await service.refresh(body.refresh_token)


@router.get("/auth/me", response_model=UserResponse)
async def me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.get("/users", response_model=list[UserResponse])
async def get_users(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: UserService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.get_all_users(limit=limit, offset=offset)


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    service: UserService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.get_user_by_id(user_id)


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    upd_data: UpdateUserRequest,
    service: UserService = Depends(),
    current_user: dict = Depends(require_user_owner),
):
    return await service.edit_user(user_id, upd_data)


@router.delete("/users/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: int,
    service: UserService = Depends(),
    current_user: dict = Depends(require_user_owner),
):
    return await service.delete_user(user_id)
