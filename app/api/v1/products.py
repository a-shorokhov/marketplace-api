from fastapi import APIRouter, Depends, File, Query, UploadFile

from core.depends import get_current_user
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
def get_products(
    service: ProductService = Depends(),
):
    return service.get_all_products()


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product_by_id(
    product_id: int,
    service: ProductService = Depends(),
):
    return service.get_product_by_id(product_id)


@router.post("/products", status_code=201, response_model=ProductResponse)
def create_product(
    raw_product: CreateProductRequest,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.create_product(raw_product)


@router.put("/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    upd_data: UpdateProductRequest,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.edit_product(product_id, upd_data)


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    service: ProductService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.delete_product(product_id)


@router.post("/products/{product_id}/image", response_model=ProductResponse)
def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    service: ProductImageService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.upload_image(product_id, file)


@router.get("/products/{product_id}/image", response_model=ProductImageUrlResponse)
def get_product_image(
    product_id: int,
    service: ProductImageService = Depends(),
):
    return service.get_image_url(product_id)


@router.delete("/products/{product_id}/image")
def delete_product_image(
    product_id: int,
    service: ProductImageService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.delete_image(product_id)


@router.get("/products/{product_id}/price", response_model=ProductPriceResponse)
def get_product_price(
    product_id: int,
    currency: str = Query(default="RUB"),
    service: ProductCurrencyService = Depends(),
):
    return service.get_product_price(product_id, currency)
