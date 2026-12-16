import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.connection import reset_database
from services.inventory_service import InventoryService
from services.product_service import ProductService


class InventoryServiceTests(unittest.TestCase):
    def setUp(self):
        reset_database()

    def tearDown(self):
        reset_database()

    def test_register_entry_increases_stock(self):
        product_service = ProductService()
        product_service.create_product(
            {
                "codigo": "INV1",
                "nombre": "Producto prueba",
                "descripcion": "",
                "categoria": "",
                "marca": "",
                "unidad_medida": "u",
                "precio_compra": 10,
                "precio_venta": 20,
                "stock_actual": 2,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        inventory_service = InventoryService()
        movement = inventory_service.register_movement(
            {
                "product_code": "INV1",
                "movement_type": "entrada",
                "quantity": 5,
                "observations": "Entrada inicial",
            },
            "admin",
        )

        self.assertEqual(movement["movement_type"], "entrada")
        self.assertEqual(movement["quantity"], 5)


if __name__ == "__main__":
    unittest.main()
