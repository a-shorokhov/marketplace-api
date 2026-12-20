from decimal import Decimal

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.database import get_db
from models.enums import OrderStatus
from models.order_items import OrderItem
from models.orders import Order
from models.products import Product


class OrderRepository:
    def __init__(self, db: Session = Depends(get_db)):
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

    def _commit(self):
        try:
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise

    def _get_items_for_order(self, order_id: int):
        return list(
            self.db.scalars(
                select(OrderItem).where(OrderItem.order_id == order_id).order_by(OrderItem.id)
            ).all()
        )

    def _restore_stock_for_items(self, items: list[OrderItem]):
        product_ids = [item.product_id for item in items]
        if not product_ids:
            return
        products = self.db.scalars(
            select(Product).where(Product.id.in_(product_ids)).with_for_update()
        ).all()
        products_by_id = {product.id: product for product in products}
        for item in items:
            product = products_by_id.get(item.product_id)
            if product is not None:
                product.stock += item.quantity

    def get_products_for_order(self, product_ids: list[int]):
        products = self.db.scalars(
            select(Product).where(Product.id.in_(product_ids)).with_for_update()
        ).all()
        return {product.id: product for product in products}

    def create_order(
        self,
        user_id: int,
        address: str,
        total_price: Decimal,
        items_data: list[dict],
        products_map: dict[int, Product],
    ):
        for item in items_data:
            products_map[item["product_id"]].stock -= item["quantity"]

        order = Order(
            user_id=user_id,
            total_price=total_price,
            address=address,
        )
        self.db.add(order)
        self.db.flush()

        order_items = []
        for item in items_data:
            order_item = OrderItem(
                order_id=order.id,
                product_id=item["product_id"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )
            self.db.add(order_item)
            order_items.append(order_item)

        self._commit()
        self.db.refresh(order)
        for order_item in order_items:
            self.db.refresh(order_item)
        return self._to_dict(order, order_items)

    def get_orders_by_user(
        self,
        user_id: int,
        status: OrderStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        stmt = select(Order).where(Order.user_id == user_id).order_by(Order.id)
        if status is not None:
            stmt = stmt.where(Order.status == status)
        stmt = stmt.limit(limit).offset(offset)
        orders = self.db.scalars(stmt).all()
        return [self._to_dict(order, self._get_items_for_order(order.id)) for order in orders]

    def get_order_by_id(self, order_id: int):
        order = self.db.get(Order, order_id)
        if order is None:
            return None
        return self._to_dict(order, self._get_items_for_order(order.id))

    def edit_order(self, order_id: int, upd_data: dict, restore_stock: bool = False):
        order = self.db.get(Order, order_id)
        if order is None:
            return None
        items = self._get_items_for_order(order.id)
        if restore_stock:
            self._restore_stock_for_items(items)
        for key, value in upd_data.items():
            setattr(order, key, value)
        self._commit()
        self.db.refresh(order)
        return self._to_dict(order, items)

    def delete_order(self, order_id: int, restore_stock: bool = False):
        order = self.db.get(Order, order_id)
        if order is not None:
            if restore_stock:
                items = self._get_items_for_order(order.id)
                self._restore_stock_for_items(items)
            self.db.delete(order)
            self._commit()
