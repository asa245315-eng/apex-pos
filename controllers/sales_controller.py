from services.sales_service import SalesService


class SalesController:
    def __init__(self, view):
        self.view = view
        self.service = SalesService()

    def register_sale(self, sale_data, user_name):
        try:
            sale = self.service.register_sale(sale_data, user_name)
            self.view.refresh_sales()
            return sale
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None
