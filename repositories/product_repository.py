from sqlalchemy import or_
from sqlalchemy.orm import Session

from models.product import Product


class ProductRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, product_data):
        product = Product(**product_data)
        self.session.add(product)
        self.session.commit()
        self.session.refresh(product)
        return product

    def get_by_code(self, code):
        return self.session.query(Product).filter(Product.codigo == code).first()

    def get_by_id(self, product_id):
        return self.session.query(Product).filter(Product.id == product_id).first()

    def search(self, term):
        keyword = f"%{term.strip().lower()}%"
        return (
            self.session.query(Product)
            .filter(
                or_(
                    Product.codigo.ilike(keyword),
                    Product.codigo_barras.ilike(keyword),
                    Product.nombre.ilike(keyword),
                )
            )
            .order_by(Product.id.desc())
            .all()
        )

    def get_all(self):
        return self.session.query(Product).order_by(Product.id.desc()).all()

    def update(self, product_id, product_data):
        product = self.session.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        for key, value in product_data.items():
            setattr(product, key, value)
        self.session.commit()
        self.session.refresh(product)
        return product

    def deactivate(self, product_id):
        product = self.session.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        product.activo = False
        self.session.commit()
        self.session.refresh(product)
        return product
