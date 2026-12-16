from sqlalchemy import Column, DateTime, Float, Integer, String
from sqlalchemy.sql import func

from database.base import Base


class CashSession(Base):
    __tablename__ = "cash_sessions"

    id = Column(Integer, primary_key=True)
    user_name = Column(String(100), nullable=False)
    opened_at = Column(DateTime(timezone=True), server_default=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)
    opening_amount = Column(Float, nullable=False, default=0.0)
    initial_amount = Column(Float, nullable=False, default=0.0)
    total_sales = Column(Float, nullable=False, default=0.0)
    cash_received = Column(Float, nullable=False, default=0.0)
    other_payments = Column(Float, nullable=False, default=0.0)
    expected_amount = Column(Float, nullable=False, default=0.0)
    counted_amount = Column(Float, nullable=False, default=0.0)
    difference = Column(Float, nullable=False, default=0.0)
    status = Column(String(20), nullable=False, default="open")
    notes = Column(String(500), nullable=True)
