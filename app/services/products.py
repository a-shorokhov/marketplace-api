from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from core.exceptions import ProductInUseException, ProductNotFoundException
from repositories.products import ProductRepository
from schemas.products import CreateProductRequest, UpdateProductRequest


class ProductService:
    def __init__(self, repository: ProductRepository = Depends()):
        self.repository = repository

    def create_product(self, raw_product: CreateProductRequest):
        return self.repository.create_product(raw_product.model_dump())

    def get_all_products(self):
        return self.repository.get_all_products()

    def get_product_by_id(self, product_id: int):
        product = self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        return product

    def edit_product(self, product_id: int, upd_data: UpdateProductRequest):
        product = self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        clear_dict = upd_data.model_dump(exclude_unset=True)
        product = self.repository.edit_product(product_id, clear_dict)

        if product is None:
            raise ProductNotFoundException()

        return product

    def delete_product(self, product_id: int):
        product = self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        try:
            self.repository.delete_product(product_id)
        except IntegrityError:
            raise ProductInUseException()

        return {
            "success": True,
            "message": "Товар удалён",
        }
