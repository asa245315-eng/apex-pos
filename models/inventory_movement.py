from sqlalchemy import Column, DateTime, Float, Integer, String
from sqlalchemy.sql import func

from database.base import Base


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, nullable=False)
    movement_type = Column(String(50), nullable=False)
    quantity = Column(Float, nullable=False, default=0.0)
    user_name = Column(String(100), nullable=False)
    observations = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
