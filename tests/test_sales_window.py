import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication

from config.settings import load_settings, save_settings
from database.connection import reset_database
from services.product_service import ProductService
from views.dashboard.sales_window import SalesWindow


class SalesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        reset_database()
        self.original_settings = load_settings()

    def tearDown(self):
        reset_database()
        save_settings(self.original_settings)

    def test_add_product_uses_selected_price_when_price_input_is_empty(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "P500",
                "nombre": "Lápiz",
                "descripcion": "",
                "categoria": "Papelería",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 10,
                "precio_venta": 25,
                "stock_actual": 5,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        window = SalesWindow()
        window.product_code_input.setText(product["codigo"])
        window.quantity_input.setText("2")
        window.unit_price_input.clear()

        window.on_add_product()

        self.assertEqual(window.table.rowCount(), 1)
        self.assertEqual(window.table.item(0, 4).text(), "25.0")
        self.assertEqual(window.unit_price_input.text(), "25.0")

    def test_taxable_product_shows_iva_and_total_in_sales_window(self):
        settings = __import__("config.settings", fromlist=["load_settings", "save_settings"]).load_settings()
        settings["iva_enabled"] = True
        settings["iva_rate"] = 16.0
        __import__("config.settings", fromlist=["save_settings"]).save_settings(settings)

        product_service = ProductService()
        existing = product_service.search_products("TEST-IVA-001")
        product = next((item for item in existing if item.get("codigo") == "TEST-IVA-001"), None)
        if not product:
            product = product_service.create_product(
                {
                    "codigo": "TEST-IVA-001",
                    "nombre": "Producto de prueba IVA",
                    "descripcion": "",
                    "categoria": "Pruebas",
                    "marca": "Apex",
                    "unidad_medida": "Pieza",
                    "precio_compra": 50,
                    "precio_venta": 100,
                    "stock_actual": 20,
                    "stock_minimo": 1,
                    "activo": True,
                    "iva_aplicable": True,
                }
            )
        elif not bool(product.get("iva_aplicable", True)):
            product = product_service.update_product(product["id"], {**product, "iva_aplicable": True})

        window = SalesWindow()
        window.product_code_input.setText(product["codigo"])
        window.quantity_input.setText("1")
        window.on_add_product()

        self.assertEqual(window.table.item(0, 6).text(), "16.00")
        self.assertEqual(window.total_label.text(), "Total: $116.00")


if __name__ == "__main__":
    unittest.main()
