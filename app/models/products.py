from sqlalchemy import CheckConstraint, Column, Integer, Numeric, String, Text

from core.database import Base


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price > 0", name="chk_product_price"),
        CheckConstraint("stock >= 0", name="chk_product_stock"),
    )

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100), nullable=False, index=True)
    price = Column(Numeric(12, 2), nullable=False)
    stock = Column(Integer, nullable=False, server_default="0")
    image_key = Column(Text)
