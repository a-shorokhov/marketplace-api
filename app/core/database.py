from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from core.config import DB_URL


Base = declarative_base()
engine = create_async_engine(DB_URL, hide_parameters=True)
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, autocommit=False, expire_on_commit=False)


async def get_db():
    async with SessionLocal() as db:
        try:
            yield db
        except Exception:
            await db.rollback()
            raise
