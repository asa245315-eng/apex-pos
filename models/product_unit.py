from sqlalchemy import Column, Float, Integer, String

from database.base import Base


class ProductUnit(Base):
    __tablename__ = "product_units"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, nullable=False)
    name = Column(String(100), nullable=False)
    quantity_in_base_unit = Column(Float, nullable=False, default=1.0)
    sale_price = Column(Float, nullable=False, default=0.0)
