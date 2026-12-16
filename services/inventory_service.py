from database.connection import SessionLocal
from repositories.inventory_repository import InventoryRepository
from repositories.product_repository import ProductRepository


class InventoryService:
    def __init__(self):
        self.session_factory = SessionLocal

    def register_movement(self, data, user_name):
        self._validate(data)
        session = self.session_factory()
        try:
            repo = InventoryRepository(session)
            product_repo = ProductRepository(session)
            product = product_repo.get_by_code(data.get("product_code"))
            if not product:
                raise ValueError("Producto no encontrado")

            delta = self._calculate_delta(data.get("movement_type"), data.get("quantity"))
            if product.stock_actual + delta < 0:
                raise ValueError("No hay suficiente stock para este ajuste")

            movement = repo.create_movement(
                {
                    "product_id": product.id,
                    "movement_type": data.get("movement_type"),
                    "quantity": float(data.get("quantity") or 0),
                    "user_name": user_name,
                    "observations": data.get("observations") or "",
                }
            )
            repo.update_product_stock(product.id, delta)
            return self._to_dict(movement, product)
        finally:
            session.close()

    def get_movements(self):
        session = self.session_factory()
        try:
            repo = InventoryRepository(session)
            product_repo = ProductRepository(session)
            movements = []
            for movement in repo.get_all():
                product = product_repo.get_by_id(movement.product_id)
                movements.append(self._to_dict(movement, product))
            return movements
        finally:
            session.close()

    def _validate(self, data):
        if not data.get("product_code"):
            raise ValueError("El producto es obligatorio")
        if not data.get("movement_type"):
            raise ValueError("El tipo de movimiento es obligatorio")
        if data.get("quantity") is None or data.get("quantity") <= 0:
            raise ValueError("La cantidad debe ser mayor que cero")

    def _calculate_delta(self, movement_type, quantity):
        quantity = float(quantity)
        if movement_type in {"entrada", "ajuste"}:
            return quantity
        if movement_type == "venta":
            return -quantity
        if movement_type == "salida":
            return -quantity
        raise ValueError("Tipo de movimiento no soportado")

    def _to_dict(self, movement, product):
        return {
            "id": movement.id,
            "product_id": movement.product_id,
            "product_code": product.codigo if product else movement.product_id,
            "movement_type": movement.movement_type,
            "quantity": movement.quantity,
            "user_name": movement.user_name,
            "observations": movement.observations,
            "created_at": movement.created_at,
        }
