from services.unit_service import UnitService


class UnitController:
    def __init__(self, view):
        self.view = view
        self.service = UnitService()

    def save_units(self, product_id, unit_definitions):
        try:
            self.service.configure_units(product_id, unit_definitions)
            self.view.refresh_units()
            return True
        except ValueError as exc:
            self.view.show_error(str(exc))
            return False

    def load_units(self, product_id):
        return self.service.get_units_for_product(product_id)
