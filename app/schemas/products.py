from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class CreateProductRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0)


class UpdateProductRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    price: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock: Optional[int] = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    category: str
    price: Decimal
    stock: int
    image_key: Optional[str] = None


class ProductImageUrlResponse(BaseModel):
    product_id: int
    image_key: str
    download_url: str


class ProductPriceResponse(BaseModel):
    product_id: int
    currency: str
    rate: Decimal
    price_rub: Decimal
    converted_price: Decimal
