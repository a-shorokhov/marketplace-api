from decimal import Decimal, ROUND_HALF_UP

from fastapi import Depends

from core.exceptions import (
    DuplicateOrderProductException,
    InsufficientStockException,
    OrderAccessDeniedException,
    OrderAlreadyCancelledException,
    OrderNotFoundException,
    ProductNotFoundException,
)
from models.enums import OrderStatus
from repositories.orders import OrderRepository
from schemas.orders import CreateOrderRequest, UpdateOrderRequest


DISCOUNT_THRESHOLD = Decimal("5000.00")
DISCOUNT_RATE = Decimal("0.10")
FREE_DELIVERY_THRESHOLD = Decimal("3000.00")
DELIVERY_FEE = Decimal("500.00")


class OrderService:
    def __init__(self, repository: OrderRepository = Depends()):
        self.repository = repository

    @staticmethod
    def _calculate_total_price(subtotal: Decimal) -> Decimal:
        discount = Decimal("0.00")
        if subtotal >= DISCOUNT_THRESHOLD:
            discount = (subtotal * DISCOUNT_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        discounted = subtotal - discount
        delivery = Decimal("0.00") if discounted >= FREE_DELIVERY_THRESHOLD else DELIVERY_FEE
        return (discounted + delivery).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    async def create_order(self, user_id: int, raw_order: CreateOrderRequest):
        product_ids = [item.product_id for item in raw_order.items]
        if len(product_ids) != len(set(product_ids)):
            raise DuplicateOrderProductException()

        products_map = await self.repository.get_products_for_order(product_ids)

        subtotal = Decimal("0.00")
        items_data = []
        for item in raw_order.items:
            product = products_map.get(item.product_id)
            if product is None:
                raise ProductNotFoundException()
            if product.stock < item.quantity:
                raise InsufficientStockException(
                    product_id=product.id,
                    available=product.stock,
                    requested=item.quantity,
                )
            subtotal += product.price * item.quantity
            items_data.append(
                {
                    "product_id": product.id,
                    "quantity": item.quantity,
                    "unit_price": product.price,
                }
            )

        total_price = self._calculate_total_price(subtotal)
        return await self.repository.create_order(
            user_id=user_id,
            address=raw_order.address,
            total_price=total_price,
            items_data=items_data,
            products_map=products_map,
        )

    async def get_orders_by_user(
        self,
        user_id: int,
        status: OrderStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        return await self.repository.get_orders_by_user(
            user_id=user_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def get_order_by_id(self, order_id: int, user_id: int):
        order = await self.repository.get_order_by_id(order_id)
        if order is None:
            raise OrderNotFoundException()
        if order["user_id"] != user_id:
            raise OrderAccessDeniedException()
        return order

    async def edit_order(self, order_id: int, user_id: int, upd_data: UpdateOrderRequest):
        order = await self.repository.get_order_by_id(order_id)
        if order is None:
            raise OrderNotFoundException()
        if order["user_id"] != user_id:
            raise OrderAccessDeniedException()
        if order["status"] == OrderStatus.cancelled:
            raise OrderAlreadyCancelledException()

        clear_dict = upd_data.model_dump(exclude_unset=True)
        restore_stock = clear_dict.get("status") == OrderStatus.cancelled
        order = await self.repository.edit_order(order_id, clear_dict, restore_stock=restore_stock)
        if order is None:
            raise OrderNotFoundException()
        return order

    async def delete_order(self, order_id: int, user_id: int):
        order = await self.repository.get_order_by_id(order_id)
        if order is None:
            raise OrderNotFoundException()
        if order["user_id"] != user_id:
            raise OrderAccessDeniedException()

        restore_stock = order["status"] != OrderStatus.cancelled
        await self.repository.delete_order(order_id, restore_stock=restore_stock)
        return {"success": True, "message": "Заказ удалён"}
