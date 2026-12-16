from sqlalchemy.orm import Session

from models.inventory_movement import InventoryMovement
from models.product import Product


class InventoryRepository:
    def __init__(self, session: Session):
        self.session = session

    def create_movement(self, movement_data):
        movement = InventoryMovement(**movement_data)
        self.session.add(movement)
        self.session.commit()
        self.session.refresh(movement)
        return movement

    def get_all(self):
        return self.session.query(InventoryMovement).order_by(InventoryMovement.created_at.desc()).all()

    def update_product_stock(self, product_id, delta):
        product = self.session.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        product.stock_actual = float(product.stock_actual or 0) + float(delta)
        self.session.commit()
        self.session.refresh(product)
        return product
