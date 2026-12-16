from sqlalchemy import CheckConstraint, Column, DateTime, Enum, ForeignKey, Integer, Numeric, Text, func

from core.database import Base
from models.enums import OrderStatus


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("total_price >= 0", name="chk_order_total_price"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT", name="fk_orders_user"), nullable=False, index=True)
    status = Column(Enum(OrderStatus, name="order_status"), nullable=False, server_default="pending")
    total_price = Column(Numeric(12, 2), nullable=False)
    address = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
