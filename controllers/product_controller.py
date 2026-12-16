from services.product_service import ProductService


class ProductController:
    def __init__(self, view):
        self.view = view
        self.service = ProductService()

    def on_new(self, data):
        try:
            product = self.service.create_product(data)
            self.view.refresh_products()
            return product
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None

    def on_edit(self, product_id, data):
        try:
            product = self.service.update_product(product_id, data)
            self.view.refresh_products()
            return product
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None

    def on_deactivate(self, product_id):
        product = self.service.deactivate_product(product_id)
        self.view.refresh_products()
        return product

    def on_search(self, name):
        return self.service.search_products(name)

    def load_products(self):
        return self.service.get_all_products()
