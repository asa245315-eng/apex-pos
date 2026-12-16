import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.connection import init_db, reset_database
from services.product_service import ProductService


class ProductServiceTests(unittest.TestCase):
    def setUp(self):
        reset_database()

    def tearDown(self):
        reset_database()

    def test_create_product_with_valid_data(self):
        service = ProductService()
        product = service.create_product(
            {
                "codigo": "P100",
                "nombre": "Café",
                "descripcion": "Granos",
                "categoria": "Bebidas",
                "marca": "Nescafé",
                "unidad_medida": "kg",
                "precio_compra": 80,
                "precio_venta": 120,
                "stock_actual": 10,
                "stock_minimo": 3,
                "activo": True,
            }
        )
        self.assertEqual(product["codigo"], "P100")
        self.assertEqual(product["nombre"], "Café")

    def test_create_product_rejects_duplicate_code(self):
        service = ProductService()
        service.create_product(
            {
                "codigo": "P001",
                "nombre": "Café",
                "descripcion": "Granos",
                "categoria": "Bebidas",
                "marca": "Nescafé",
                "unidad_medida": "kg",
                "precio_compra": 80,
                "precio_venta": 120,
                "stock_actual": 10,
                "stock_minimo": 3,
                "activo": True,
            }
        )
        with self.assertRaises(ValueError):
            service.create_product(
                {
                    "codigo": "P001",
                    "nombre": "Té",
                    "descripcion": "",
                    "categoria": "Bebidas",
                    "marca": "",
                    "unidad_medida": "kg",
                    "precio_compra": 70,
                    "precio_venta": 100,
                    "stock_actual": 5,
                    "stock_minimo": 2,
                    "activo": True,
                }
            )

    def test_search_products_matches_code_barcode_and_name(self):
        service = ProductService()
        service.create_product(
            {
                "codigo": "P200",
                "nombre": "Pluma Azul",
                "descripcion": "",
                "categoria": "Papelería",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 5,
                "precio_venta": 8,
                "stock_actual": 4,
                "stock_minimo": 1,
                "activo": True,
                "barcode": "7501031311309",
            }
        )

        by_code = service.search_products("P200")
        by_barcode = service.search_products("7501031311309")
        by_name = service.search_products("Pluma")

        self.assertTrue(by_code)
        self.assertTrue(by_barcode)
        self.assertTrue(by_name)


if __name__ == "__main__":
    unittest.main()
