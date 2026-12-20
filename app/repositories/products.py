from decimal import Decimal

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.products import Product


class ProductInUseError(Exception):
    pass


class ProductRepository:
    def __init__(self, db: AsyncSession = Depends(get_db)):
        self.db = db

    @staticmethod
    def _to_dict(product: Product):
        return {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "category": product.category,
            "price": product.price,
            "stock": product.stock,
            "image_key": product.image_key,
        }

    async def _commit(self):
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            orig = getattr(exc.orig, "__cause__", exc.orig)
            sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
            if sqlstate == "23503":
                raise ProductInUseError from None
            raise
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def create_product(self, data: dict):
        product = Product(**data)
        self.db.add(product)
        await self._commit()
        await self.db.refresh(product)
        return self._to_dict(product)

    async def get_all_products(
        self,
        category: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        stmt = select(Product).order_by(Product.id)
        if category is not None:
            stmt = stmt.where(Product.category == category)
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
        if search is not None:
            stmt = stmt.where(Product.name.ilike(f"%{search}%"))
        stmt = stmt.limit(limit).offset(offset)
        result = await self.db.scalars(stmt)
        products = result.all()
        return [self._to_dict(product) for product in products]

    async def get_product_by_id(self, product_id: int):
        product = await self.db.get(Product, product_id)
        return self._to_dict(product) if product is not None else None

    async def edit_product(self, product_id: int, upd_data: dict):
        product = await self.db.get(Product, product_id)
        if product is None:
            return None
        for key, value in upd_data.items():
            setattr(product, key, value)
        await self._commit()
        await self.db.refresh(product)
        return self._to_dict(product)

    async def delete_product(self, product_id: int):
        product = await self.db.get(Product, product_id)
        if product is not None:
            await self.db.delete(product)
            await self._commit()
