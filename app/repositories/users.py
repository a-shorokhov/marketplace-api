from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.users import User


class UserAlreadyExistsError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass


class UserHasContentError(Exception):
    pass


class UserRepository:
    def __init__(self, db: AsyncSession = Depends(get_db)):
        self.db = db

    @staticmethod
    def _to_dict(user: User):
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        }

    async def _commit(self):
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            orig = getattr(exc.orig, "__cause__", exc.orig)
            sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
            constraint = getattr(orig, "constraint_name", None) or getattr(
                getattr(orig, "diag", None), "constraint_name", None
            )
            if sqlstate == "23505":
                if constraint == "uq_users_username":
                    raise UserAlreadyExistsError from None
                if constraint == "uq_users_email":
                    raise EmailAlreadyExistsError from None
            if sqlstate == "23503":
                raise UserHasContentError from None
            raise
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def create_user(self, username: str, email: str, hashed_password: str):
        user = User(username=username, email=email, hashed_password=hashed_password)
        self.db.add(user)
        await self._commit()
        await self.db.refresh(user)
        return self._to_dict(user)

    async def get_all_users(self, limit: int = 20, offset: int = 0):
        stmt = select(User).order_by(User.id).limit(limit).offset(offset)
        result = await self.db.scalars(stmt)
        users = result.all()
        return [self._to_dict(user) for user in users]

    async def get_user_by_id(self, user_id: int):
        user = await self.db.get(User, user_id)
        return self._to_dict(user) if user is not None else None

    async def get_user_by_username(self, username: str):
        user = await self.db.scalar(select(User).where(User.username == username))
        return self._to_dict(user) if user is not None else None

    async def edit_user(self, user_id: int, upd_data: dict):
        user = await self.db.get(User, user_id)
        if user is None:
            return None
        for key, value in upd_data.items():
            setattr(user, key, value)
        await self._commit()
        await self.db.refresh(user)
        return self._to_dict(user)

    async def delete_user(self, user_id: int):
        user = await self.db.get(User, user_id)
        if user is not None:
            await self.db.delete(user)
            await self._commit()

    async def get_user_for_auth(self, username: str):
        return await self.db.scalar(
            select(User).where(User.username == username)
        )
