from sqlalchemy import Column, DateTime, Integer, String, Float
from sqlalchemy.sql import func

from database.base import Base


class CashMovement(Base):
    __tablename__ = "cash_movements"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, nullable=False)
    user_name = Column(String(100), nullable=False)
    movement_type = Column(String(20), nullable=False)
    amount = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    notes = Column(String(500), nullable=True)
