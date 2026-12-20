from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1 import orders_router, products_router, reviews_router, users_router
from core.config import settings
from core.database import Base, engine
from core.handlers import register_exception_handlers
from core.middleware import register_request_logging_middleware


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Marketplace API", version="1.0.0", lifespan=lifespan)
register_request_logging_middleware(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
)
register_exception_handlers(app)

app.include_router(users_router)
app.include_router(products_router)
app.include_router(reviews_router)
app.include_router(orders_router)
