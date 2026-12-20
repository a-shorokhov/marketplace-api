import asyncio
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, UploadFile
from sqlalchemy.exc import IntegrityError

from adapters.currency.base import (
    CurrencyRateAdapter,
    CurrencyRateError,
    UnsupportedCurrencyError,
)
from adapters.file_storage.base import FileStorageAdapter, FileStorageError, StoredFileNotFound
from core.depends import get_currency_adapter, get_file_storage
from core.exceptions import (
    CurrencyServiceUnavailableException,
    EmptyFileException,
    FileStorageException,
    FileTooLargeException,
    ProductImageNotFoundException,
    ProductInUseException,
    ProductNotFoundException,
    UnsupportedCurrencyException,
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

    async def create_product(self, raw_product: CreateProductRequest):
        return await self.repository.create_product(raw_product.model_dump())

    async def get_all_products(
        self,
        category: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        return await self.repository.get_all_products(
            category=category,
            min_price=min_price,
            max_price=max_price,
            search=search,
            limit=limit,
            offset=offset,
        )

    async def get_product_by_id(self, product_id: int):
        product = await self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        return product

    async def edit_product(self, product_id: int, upd_data: UpdateProductRequest):
        product = await self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        clear_dict = upd_data.model_dump(exclude_unset=True)
        product = await self.repository.edit_product(product_id, clear_dict)

        if product is None:
            raise ProductNotFoundException()

        return product

    async def delete_product(self, product_id: int):
        product = await self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductNotFoundException()

        try:
            await self.repository.delete_product(product_id)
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

    async def upload_image(self, product_id: int, file: UploadFile):
        product = await self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()

        content_type = (file.content_type or "").lower()
        ext = Path(file.filename or "").suffix.lower()
        if content_type not in ALLOWED_IMAGE_CONTENT_TYPES or (ext and ext not in ALLOWED_IMAGE_EXTENSIONS):
            raise UnsupportedImageTypeException()

        data = await file.read(MAX_IMAGE_SIZE_BYTES + 1)
        if not data:
            raise EmptyFileException()
        if len(data) > MAX_IMAGE_SIZE_BYTES:
            raise FileTooLargeException()

        file_ext = ext or ALLOWED_IMAGE_CONTENT_TYPES[content_type]
        key = f"products/{product_id}/{uuid4().hex}{file_ext}"
        old_key = product["image_key"]

        try:
            await asyncio.to_thread(self.storage.upload_file, key, data, content_type)
        except FileStorageError as error:
            raise FileStorageException(str(error))

        updated_product = await self.repository.edit_product(product_id, {"image_key": key})
        if old_key and old_key != key:
            try:
                await asyncio.to_thread(self.storage.delete_file, old_key)
            except FileStorageError:
                pass

        return updated_product

    async def get_image_url(self, product_id: int):
        product = await self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()
        if not product["image_key"]:
            raise ProductImageNotFoundException()

        try:
            download_url = await asyncio.to_thread(self.storage.get_download_url, product["image_key"])
        except StoredFileNotFound:
            raise ProductImageNotFoundException()
        except FileStorageError as error:
            raise FileStorageException(str(error))

        return {
            "product_id": product_id,
            "image_key": product["image_key"],
            "download_url": download_url,
        }

    async def delete_image(self, product_id: int):
        product = await self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()
        if not product["image_key"]:
            raise ProductImageNotFoundException()

        try:
            await asyncio.to_thread(self.storage.delete_file, product["image_key"])
        except FileStorageError as error:
            raise FileStorageException(str(error))

        await self.repository.edit_product(product_id, {"image_key": None})

        return {
            "success": True,
            "message": "Изображение товара удалено",
        }


class ProductCurrencyService:
    def __init__(
        self,
        repository: ProductRepository = Depends(),
        currency_adapter: CurrencyRateAdapter = Depends(get_currency_adapter),
    ):
        self.repository = repository
        self.currency_adapter = currency_adapter

    async def get_product_price(self, product_id: int, currency: str):
        product = await self.repository.get_product_by_id(product_id)
        if product is None:
            raise ProductNotFoundException()

        code = currency.upper()
        try:
            rate = await self.currency_adapter.get_rate_to_rub(code)
        except UnsupportedCurrencyError:
            raise UnsupportedCurrencyException(code)
        except CurrencyRateError as error:
            raise CurrencyServiceUnavailableException(str(error))

        price_rub = Decimal(product["price"])
        converted_price = (price_rub / rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return {
            "product_id": product_id,
            "currency": code,
            "rate": rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
            "price_rub": price_rub,
            "converted_price": converted_price,
        }
