from pathlib import Path
from uuid import uuid4

from fastapi import Depends, UploadFile
from sqlalchemy.exc import IntegrityError

from adapters.file_storage.base import FileStorageAdapter, FileStorageError, StoredFileNotFound
from core.depends import get_file_storage
from core.exceptions import (
    EmptyFileException,
    FileStorageException,
    FileTooLargeException,
    ProductImageNotFoundException,
    ProductInUseException,
    ProductNotFoundException,
    UnsupportedImageTypeException,
)
from repositories.products import ProductRepository
from schemas.products import CreateProductRequest, UpdateProductRequest


MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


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


class ProductImageService:
    def __init__(
        self,
        repository: ProductRepository = Depends(),
        storage: FileStorageAdapter = Depends(get_file_storage),
    ):
        self.repository = repository
        self.storage = storage

    def upload_image(self, product_id: int, file: UploadFile):
        product = self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()

        content_type = (file.content_type or "").lower()
        ext = Path(file.filename or "").suffix.lower()
        if content_type not in ALLOWED_IMAGE_CONTENT_TYPES or (ext and ext not in ALLOWED_IMAGE_EXTENSIONS):
            raise UnsupportedImageTypeException()

        data = file.file.read(MAX_IMAGE_SIZE_BYTES + 1)
        if not data:
            raise EmptyFileException()
        if len(data) > MAX_IMAGE_SIZE_BYTES:
            raise FileTooLargeException()

        file_ext = ext or ALLOWED_IMAGE_CONTENT_TYPES[content_type]
        key = f"products/{product_id}/{uuid4().hex}{file_ext}"
        old_key = product["image_key"]

        try:
            self.storage.upload_file(key=key, data=data, content_type=content_type)
        except FileStorageError as error:
            raise FileStorageException(str(error))

        updated_product = self.repository.edit_product(product_id, {"image_key": key})
        if old_key and old_key != key:
            try:
                self.storage.delete_file(old_key)
            except FileStorageError:
                pass

        return updated_product

    def get_image_url(self, product_id: int):
        product = self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()
        if not product["image_key"]:
            raise ProductImageNotFoundException()

        try:
            download_url = self.storage.get_download_url(product["image_key"])
        except StoredFileNotFound:
            raise ProductImageNotFoundException()
        except FileStorageError as error:
            raise FileStorageException(str(error))

        return {
            "product_id": product_id,
            "image_key": product["image_key"],
            "download_url": download_url,
        }

    def delete_image(self, product_id: int):
        product = self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()
        if not product["image_key"]:
            raise ProductImageNotFoundException()

        try:
            self.storage.delete_file(product["image_key"])
        except FileStorageError as error:
            raise FileStorageException(str(error))

        self.repository.edit_product(product_id, {"image_key": None})

        return {
            "success": True,
            "message": "Изображение товара удалено",
        }
