from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from models.enums import OrderStatus


class OrderItemRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class CreateOrderRequest(BaseModel):
    address: str = Field(min_length=5, max_length=500)
    items: list[OrderItemRequest] = Field(min_length=1)


class UpdateOrderRequest(BaseModel):
    status: Optional[OrderStatus] = None
    address: Optional[str] = Field(default=None, min_length=5, max_length=500)


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal


class OrderResponse(BaseModel):
    id: int
    user_id: int
    status: OrderStatus
    total_price: Decimal
    address: str
    created_at: datetime
    items: list[OrderItemResponse]
