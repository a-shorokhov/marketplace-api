from fastapi import APIRouter, Depends

from core.depends import get_current_user
from schemas.products import (
    CreateProductRequest,
    ProductResponse,
    UpdateProductRequest,
)
from services.products import ProductService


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
