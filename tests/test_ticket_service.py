import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import load_settings, save_settings
from database.connection import reset_database
from services.product_service import ProductService
from services.sales_service import SalesService
from services.ticket_service import TicketService


class TicketServiceTests(unittest.TestCase):
    def setUp(self):
        reset_database()
        self.original = load_settings()
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)

    def tearDown(self):
        save_settings(self.original)

    def test_ticket_uses_persisted_tax_and_payment_values(self):
        product = ProductService().create_product({
            "codigo": "TIVA001",
            "nombre": "Producto ticket IVA",
            "precio_compra": 10,
            "precio_venta": 100,
            "stock_actual": 2,
            "stock_minimo": 1,
            "activo": True,
            "iva_aplicable": True,
        })
        sale = SalesService().register_sale({
            "products": [{"product_id": product["id"], "quantity": 1, "unit_price": 100}],
            "discount": 0,
            "amount_received": 116,
            "payment_method": "tarjeta",
        }, "admin")

        ticket = TicketService().generate_ticket(sale["id"])
        content = ticket["content"]
        self.assertIn("IVA: $16.00", content)
        self.assertIn("Total: $116.00", content)
        self.assertIn("Método de pago: tarjeta", content)
        self.assertTrue(Path(ticket["pdf_path"]).exists())


if __name__ == "__main__":
    unittest.main()
