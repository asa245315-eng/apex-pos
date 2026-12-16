from services.inventory_service import InventoryService


class InventoryController:
    def __init__(self, view):
        self.view = view
        self.service = InventoryService()

    def register_movement(self, data, user_name):
        try:
            movement = self.service.register_movement(data, user_name)
            self.view.refresh_movements()
            return movement
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None

    def load_movements(self):
        return self.service.get_movements()
