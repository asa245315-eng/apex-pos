from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String

from database.base import Base


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True)
    user_name = Column(String(100), nullable=False)
    cash_session_id = Column(Integer, nullable=True, default=None)
    subtotal = Column(Float, nullable=False, default=0.0)
    discount = Column(Float, nullable=False, default=0.0)
    discount_type = Column(String(20), nullable=False, default="fixed")
    total = Column(Float, nullable=False, default=0.0)
    iva = Column(Float, nullable=False, default=0.0)
    payment_method = Column(String(30), nullable=False, default="efectivo")
    amount_received = Column(Float, nullable=False, default=0.0)
    change = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), default=datetime.now)
