from database.connection import SessionLocal
from repositories.product_repository import ProductRepository
from repositories.unit_repository import UnitRepository


class UnitService:
    def __init__(self):
        self.session_factory = SessionLocal

    def configure_units(self, product_id, unit_definitions):
        self._validate(unit_definitions)
        session = self.session_factory()
        try:
            product_repo = ProductRepository(session)
            product = product_repo.get_all()
            if not any(item.id == product_id for item in product):
                raise ValueError("Producto no encontrado")

            unit_repo = UnitRepository(session)
            for unit_data in unit_definitions:
                if unit_repo.get_by_name(product_id, unit_data["name"]):
                    raise ValueError(f"La presentación '{unit_data['name']}' ya existe")
            for unit_data in unit_definitions:
                unit_repo.create(
                    {
                        "product_id": product_id,
                        "name": unit_data["name"],
                        "quantity_in_base_unit": float(unit_data["quantity_in_base_unit"]),
                        "sale_price": float(unit_data.get("sale_price", 0) or 0),
                    }
                )
            return True
        finally:
            session.close()

    def get_units_for_product(self, product_id):
        session = self.session_factory()
        try:
            repo = UnitRepository(session)
            return [
                {
                    "id": unit.id,
                    "product_id": unit.product_id,
                    "name": unit.name,
                    "quantity_in_base_unit": unit.quantity_in_base_unit,
                    "sale_price": unit.sale_price,
                }
                for unit in repo.get_by_product(product_id)
            ]
        finally:
            session.close()

    def _validate(self, unit_definitions):
        seen = set()
        for unit_data in unit_definitions:
            name = unit_data.get("name", "").strip()
            quantity = unit_data.get("quantity_in_base_unit")
            if not name:
                raise ValueError("El nombre de la presentación es obligatorio")
            if name in seen:
                raise ValueError("No se permiten presentaciones repetidas")
            if quantity is None or quantity <= 0:
                raise ValueError("La cantidad debe ser mayor que cero")
            seen.add(name)
