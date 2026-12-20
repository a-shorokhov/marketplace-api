from typing import Optional

from fastapi import APIRouter, Depends, Query

from core.depends import get_current_user
from models.enums import OrderStatus
from schemas.orders import (
    CreateOrderRequest,
    OrderResponse,
    UpdateOrderRequest,
)
from services.orders import OrderService


router = APIRouter(tags=["orders"])


@router.post("/orders", status_code=201, response_model=OrderResponse)
def create_order(
    raw_order: CreateOrderRequest,
    service: OrderService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.create_order(current_user["id"], raw_order)


@router.get("/orders", response_model=list[OrderResponse])
def get_orders(
    status: Optional[OrderStatus] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: OrderService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.get_orders_by_user(
        user_id=current_user["id"],
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: int,
    service: OrderService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.get_order_by_id(order_id, current_user["id"])


@router.put("/orders/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int,
    upd_data: UpdateOrderRequest,
    service: OrderService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.edit_order(order_id, current_user["id"], upd_data)


@router.delete("/orders/{order_id}")
def delete_order(
    order_id: int,
    service: OrderService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.delete_order(order_id, current_user["id"])
