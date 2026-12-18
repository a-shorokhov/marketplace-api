from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.database import get_db
from models.products import Product


class ProductRepository:
    def __init__(self, db: Session = Depends(get_db)):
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

    def _commit(self):
        try:
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise

    def create_product(self, data: dict):
        product = Product(**data)
        self.db.add(product)
        self._commit()
        self.db.refresh(product)
        return self._to_dict(product)

    def get_all_products(self):
        products = self.db.scalars(select(Product).order_by(Product.id)).all()
        return [self._to_dict(product) for product in products]

    def get_product_by_id(self, product_id: int):
        product = self.db.get(Product, product_id)
        return self._to_dict(product) if product is not None else None

    def edit_product(self, product_id: int, upd_data: dict):
        product = self.db.get(Product, product_id)
        if product is None:
            return None
        for key, value in upd_data.items():
            setattr(product, key, value)
        self._commit()
        self.db.refresh(product)
        return self._to_dict(product)

    def delete_product(self, product_id: int):
        product = self.db.get(Product, product_id)
        if product is not None:
            self.db.delete(product)
            self._commit()
