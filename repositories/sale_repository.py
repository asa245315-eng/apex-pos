import re
from datetime import datetime, time

from sqlalchemy.orm import Session

from models.cash_session import CashSession
from models.product import Product
from models.sale import Sale
from models.sale_detail import SaleDetail


class SaleRepository:
    def __init__(self, session: Session):
        self.session = session

    def create_sale(self, sale_data):
        sale = Sale(**sale_data)
        self.session.add(sale)
        self.session.commit()
        self.session.refresh(sale)
        return sale

    def create_detail(self, detail_data):
        detail = SaleDetail(**detail_data)
        self.session.add(detail)
        self.session.commit()
        self.session.refresh(detail)
        return detail

    def get_product(self, product_id):
        return self.session.query(Product).filter(Product.id == product_id).first()

    def update_product_stock(self, product_id, new_stock):
        product = self.get_product(product_id)
        if product:
            product.stock_actual = new_stock
            self.session.commit()
            self.session.refresh(product)
        return product

    def get_sales(self, folio=None, start_date=None, end_date=None, session_id=None):
        query = self.session.query(Sale)
        if folio:
            digits = re.search(r"(\d+)$", folio.strip())
            if not digits:
                return []
            query = query.filter(Sale.id == int(digits.group(1)))
        if start_date:
            query = query.filter(Sale.created_at >= datetime.combine(start_date, time.min))
        if end_date:
            query = query.filter(Sale.created_at <= datetime.combine(end_date, time.max))
        if session_id is not None:
            query = query.filter(Sale.cash_session_id == session_id)
        return query.order_by(Sale.created_at.desc(), Sale.id.desc()).all()

    def get_sale_details(self, sale_id):
        rows = (
            self.session.query(SaleDetail, Product)
            .outerjoin(Product, Product.id == SaleDetail.product_id)
            .filter(SaleDetail.sale_id == sale_id)
            .order_by(SaleDetail.id)
            .all()
        )
        return [
            {
                "product_id": detail.product_id,
                "product_code": product.codigo if product else str(detail.product_id),
                "description": product.nombre if product else "Producto no disponible",
                "quantity": detail.quantity,
                "unit_name": detail.unit_name,
                "unit_price": detail.unit_price,
                "discount": detail.discount,
                "discount_type": detail.discount_type,
                "iva_rate": detail.iva_rate,
                "iva": detail.iva,
                "line_total": detail.line_total,
            }
            for detail, product in rows
        ]

    def get_cash_session(self, session_id):
        if session_id is None:
            return None
        return self.session.query(CashSession).filter(CashSession.id == session_id).first()
