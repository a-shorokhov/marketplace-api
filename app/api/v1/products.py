from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile

from core.depends import get_current_user
from schemas.common import MessageResponse
from schemas.products import (
    CreateProductRequest,
    ProductImageUrlResponse,
    ProductPriceResponse,
    ProductResponse,
    UpdateProductRequest,
)
from services.products import ProductCurrencyService, ProductImageService, ProductService


router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductResponse])
async def get_products(
    category: Optional[str] = Query(default=None),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: ProductService = Depends(),
):
    return await service.get_all_products(
        category=category,
        min_price=min_price,
        max_price=max_price,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product_by_id(
    product_id: int,
    service: ProductService = Depends(),
):
    return await service.get_product_by_id(product_id)


@router.post("/products", status_code=201, response_model=ProductResponse)
async def create_product(
    raw_product: CreateProductRequest,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.create_product(raw_product)


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    upd_data: UpdateProductRequest,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.edit_product(product_id, upd_data)


@router.delete("/products/{product_id}", response_model=MessageResponse)
async def delete_product(
    product_id: int,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.delete_product(product_id)


@router.post("/products/{product_id}/image", response_model=ProductResponse)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    service: ProductImageService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.upload_image(product_id, file)


@router.get("/products/{product_id}/image", response_model=ProductImageUrlResponse)
async def get_product_image(
    product_id: int,
    service: ProductImageService = Depends(),
):
    return await service.get_image_url(product_id)


@router.delete("/products/{product_id}/image", response_model=MessageResponse)
async def delete_product_image(
    product_id: int,
    service: ProductImageService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.delete_image(product_id)


@router.get("/products/{product_id}/price", response_model=ProductPriceResponse)
async def get_product_price(
    product_id: int,
    currency: str = Query(default="RUB", min_length=3, max_length=3),
    service: ProductCurrencyService = Depends(),
):
    return await service.get_product_price(product_id, currency)
