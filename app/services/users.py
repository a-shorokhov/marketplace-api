import jwt
from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from core.exceptions import (
    EmailAlreadyExistsException,
    IncorrectCredentialsException,
    InvalidTokenException,
    UserAlreadyExistsException,
    UserHasContentException,
    UserNotFoundException,
)
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from repositories.users import EmailAlreadyExistsError, UserAlreadyExistsError, UserRepository
from schemas.users import CreateUserRequest, UpdateUserRequest


class UserService:
    def __init__(self, repository: UserRepository = Depends()):
        self.repository = repository

    async def create_user(self, raw_user: CreateUserRequest):
        if await self.repository.get_user_by_username(raw_user.username):
            raise UserAlreadyExistsException()

        try:
            user = await self.repository.create_user(
                raw_user.username,
                raw_user.email,
                hash_password(raw_user.password),
            )
        except EmailAlreadyExistsError:
            raise EmailAlreadyExistsException()
        except UserAlreadyExistsError:
            raise UserAlreadyExistsException()

        return {
            "success": True,
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
        }

    async def login(self, username: str, password: str):
        user = await self.repository.get_user_for_auth(username)

        if user is None or not verify_password(password, user.hashed_password):
            raise IncorrectCredentialsException()

        token_data = {"username": user.username, "user_id": user.id}

        return {
            "success": True,
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str):
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            username = payload["username"]
            user_id = payload["user_id"]
            if not isinstance(username, str) or type(user_id) is not int:
                raise InvalidTokenException()
        except jwt.InvalidTokenError:
            raise InvalidTokenException() from None

        user = await self.repository.get_user_by_username(username)
        if user is None or user["id"] != user_id:
            raise InvalidTokenException()

        token_data = {"username": user["username"], "user_id": user["id"]}

        return {
            "success": True,
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }

    async def get_all_users(self):
        return await self.repository.get_all_users()

    async def get_user_by_id(self, user_id: int):
        user = await self.repository.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundException()
        return {"success": True, "id": user["id"], "username": user["username"], "email": user["email"]}

    async def edit_user(self, user_id: int, upd_data: UpdateUserRequest):
        if await self.repository.get_user_by_id(user_id) is None:
            raise UserNotFoundException()

        clear_dict = {k: v for k, v in upd_data.model_dump().items() if v}
        if "password" in clear_dict:
            clear_dict["hashed_password"] = hash_password(clear_dict.pop("password"))

        try:
            user = await self.repository.edit_user(user_id, clear_dict)
        except EmailAlreadyExistsError:
            raise EmailAlreadyExistsException()

        if user is None:
            raise UserNotFoundException()
        return {"success": True, "id": user["id"], "username": user["username"], "email": user["email"]}

    async def delete_user(self, user_id: int):
        if await self.repository.get_user_by_id(user_id) is None:
            raise UserNotFoundException()

        try:
            await self.repository.delete_user(user_id)
        except IntegrityError:
            raise UserHasContentException()

        return {"success": True, "message": "Пользователь удалён"}
