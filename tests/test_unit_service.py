import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.connection import reset_database
from services.product_service import ProductService
from services.unit_service import UnitService


class UnitServiceTests(unittest.TestCase):
    def setUp(self):
        reset_database()

    def tearDown(self):
        reset_database()

    def test_configure_units_creates_presentations(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "U100",
                "nombre": "Lápiz",
                "descripcion": "",
                "categoria": "Papelería",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 10,
                "precio_venta": 12,
                "stock_actual": 100,
                "stock_minimo": 10,
                "activo": True,
            }
        )

        unit_service = UnitService()
        ok = unit_service.configure_units(
            product["id"],
            [
                {"name": "Caja", "quantity_in_base_unit": 12, "sale_price": 120},
                {"name": "Pieza", "quantity_in_base_unit": 1, "sale_price": 12},
            ],
        )

        self.assertTrue(ok)
        units = unit_service.get_units_for_product(product["id"])
        self.assertEqual(len(units), 2)

    def test_duplicate_unit_name_is_rejected(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "U101",
                "nombre": "Pluma",
                "descripcion": "",
                "categoria": "Papelería",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 20,
                "precio_venta": 25,
                "stock_actual": 50,
                "stock_minimo": 5,
                "activo": True,
            }
        )

        unit_service = UnitService()
        unit_service.configure_units(
            product["id"],
            [{"name": "Caja", "quantity_in_base_unit": 24, "sale_price": 250}],
        )

        with self.assertRaises(ValueError):
            unit_service.configure_units(
                product["id"],
                [{"name": "Caja", "quantity_in_base_unit": 12, "sale_price": 100}],
            )


if __name__ == "__main__":
    unittest.main()
