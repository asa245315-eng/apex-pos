from sqlalchemy import Column, Float, Integer, String

from database.base import Base


class SaleDetail(Base):
    __tablename__ = "sale_details"

    id = Column(Integer, primary_key=True)
    sale_id = Column(Integer, nullable=False)
    product_id = Column(Integer, nullable=False)
    quantity = Column(Float, nullable=False, default=0.0)
    unit_name = Column(String(100), nullable=False)
    unit_quantity = Column(Float, nullable=False, default=1.0)
    unit_price = Column(Float, nullable=False, default=0.0)
    line_total = Column(Float, nullable=False, default=0.0)
    discount = Column(Float, nullable=False, default=0.0)
    discount_type = Column(String(20), nullable=False, default="fixed")
    iva_rate = Column(Float, nullable=False, default=0.0)
    iva = Column(Float, nullable=False, default=0.0)
