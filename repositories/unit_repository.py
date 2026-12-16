from sqlalchemy.orm import Session

from models.product_unit import ProductUnit


class UnitRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, unit_data):
        unit = ProductUnit(**unit_data)
        self.session.add(unit)
        self.session.commit()
        self.session.refresh(unit)
        return unit

    def get_by_product(self, product_id):
        return self.session.query(ProductUnit).filter(ProductUnit.product_id == product_id).all()

    def get_by_name(self, product_id, name):
        return self.session.query(ProductUnit).filter(
            ProductUnit.product_id == product_id,
            ProductUnit.name == name,
        ).first()
