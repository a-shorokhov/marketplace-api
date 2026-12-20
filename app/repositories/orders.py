from collections.abc import Callable
from decimal import Decimal

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.enums import OrderStatus
from models.order_items import OrderItem
from models.orders import Order
from models.products import Product


class OrderProductNotFoundError(Exception):
    pass


class InsufficientStockError(Exception):
    def __init__(self, product_id: int, available: int, requested: int):
        self.product_id = product_id
        self.available = available
        self.requested = requested


class OrderRepository:
    def __init__(self, db: AsyncSession = Depends(get_db)):
        self.db = db

    @staticmethod
    def _item_to_dict(item: OrderItem):
        return {
            "id": item.id,
            "product_id": item.product_id,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
        }

    @classmethod
    def _to_dict(cls, order: Order, items: list[OrderItem]):
        return {
            "id": order.id,
            "user_id": order.user_id,
            "status": order.status,
            "total_price": order.total_price,
            "address": order.address,
            "created_at": order.created_at,
            "items": [cls._item_to_dict(item) for item in items],
        }

    async def _commit(self):
        try:
            await self.db.commit()
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def _get_items_for_orders(self, order_ids: list[int]) -> dict[int, list[OrderItem]]:
        if not order_ids:
            return {}
        result = await self.db.scalars(
            select(OrderItem)
            .where(OrderItem.order_id.in_(order_ids))
            .order_by(OrderItem.order_id, OrderItem.id)
        )
        items_by_order: dict[int, list[OrderItem]] = {order_id: [] for order_id in order_ids}
        for item in result.all():
            items_by_order[item.order_id].append(item)
        return items_by_order

    async def _restore_stock_for_items(self, items: list[OrderItem]):
        product_ids = sorted({item.product_id for item in items})
        if not product_ids:
            return
        result = await self.db.scalars(
            select(Product).where(Product.id.in_(product_ids)).order_by(Product.id).with_for_update()
        )
        products_by_id = {product.id: product for product in result.all()}
        for item in items:
            product = products_by_id.get(item.product_id)
            if product is not None:
                product.stock += item.quantity

    async def create_order(
        self,
        user_id: int,
        address: str,
        items_request: list[dict],
        calculate_total: Callable[[Decimal], Decimal],
    ):
        product_ids = sorted(item["product_id"] for item in items_request)
        result = await self.db.scalars(
            select(Product).where(Product.id.in_(product_ids)).order_by(Product.id).with_for_update()
        )
        products_map = {product.id: product for product in result.all()}

        subtotal = Decimal("0.00")
        items_data = []
        for item in items_request:
            product = products_map.get(item["product_id"])
            if product is None:
                await self.db.rollback()
                raise OrderProductNotFoundError()
            if product.stock < item["quantity"]:
                await self.db.rollback()
                raise InsufficientStockError(product.id, product.stock, item["quantity"])
            subtotal += product.price * item["quantity"]
            items_data.append({"product": product, "quantity": item["quantity"], "unit_price": product.price})

        total_price = calculate_total(subtotal)
        for item in items_data:
            item["product"].stock -= item["quantity"]

        order = Order(user_id=user_id, total_price=total_price, address=address)
        self.db.add(order)
        await self.db.flush()

        order_items = [
            OrderItem(
                order_id=order.id,
                product_id=item["product"].id,
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )
            for item in items_data
        ]
        self.db.add_all(order_items)
        await self._commit()
        await self.db.refresh(order)
        for order_item in order_items:
            await self.db.refresh(order_item)
        return self._to_dict(order, order_items)

    async def get_orders_by_user(
        self,
        user_id: int,
        status: OrderStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        stmt = select(Order).where(Order.user_id == user_id).order_by(Order.id)
        if status is not None:
            stmt = stmt.where(Order.status == status)
        result = await self.db.scalars(stmt.limit(limit).offset(offset))
        orders = list(result.all())
        items_by_order = await self._get_items_for_orders([order.id for order in orders])
        return [self._to_dict(order, items_by_order.get(order.id, [])) for order in orders]

    async def get_order_by_id(self, order_id: int):
        order = await self.db.get(Order, order_id)
        if order is None:
            return None
        items_by_order = await self._get_items_for_orders([order.id])
        return self._to_dict(order, items_by_order.get(order.id, []))

    async def edit_order(self, order_id: int, upd_data: dict, restore_stock: bool = False):
        order = await self.db.scalar(select(Order).where(Order.id == order_id).with_for_update())
        if order is None:
            return None
        items = (await self._get_items_for_orders([order.id])).get(order.id, [])
        if restore_stock and order.status != OrderStatus.cancelled:
            await self._restore_stock_for_items(items)
        for key, value in upd_data.items():
            setattr(order, key, value)
        await self._commit()
        await self.db.refresh(order)
        return self._to_dict(order, items)

    async def delete_order(self, order_id: int, restore_stock: bool = False):
        order = await self.db.scalar(select(Order).where(Order.id == order_id).with_for_update())
        if order is not None:
            if restore_stock and order.status != OrderStatus.cancelled:
                items = (await self._get_items_for_orders([order.id])).get(order.id, [])
                await self._restore_stock_for_items(items)
            await self.db.delete(order)
            await self._commit()
