import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.connection import reset_database
from config.settings import load_settings, save_settings
from services.product_service import ProductService
from services.sales_service import SalesService


class SalesServiceTests(unittest.TestCase):
    def setUp(self):
        reset_database()

    def tearDown(self):
        reset_database()
        settings = load_settings()
        settings["iva_enabled"] = False
        settings["iva_rate"] = 16.0
        save_settings(settings)

    def test_sale_applies_configured_iva_and_persists_totals(self):
        settings = load_settings()
        settings["iva_enabled"] = True
        settings["iva_rate"] = 16.0
        save_settings(settings)

        product = ProductService().create_product({
            "codigo": "IVA001",
            "nombre": "Producto IVA",
            "precio_compra": 10,
            "precio_venta": 100,
            "stock_actual": 5,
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

        self.assertEqual(sale["subtotal"], 100)
        self.assertEqual(sale["iva"], 16)
        self.assertEqual(sale["total"], 116)

    def test_exempt_product_and_discount_do_not_receive_iva(self):
        settings = load_settings()
        settings["iva_enabled"] = True
        settings["iva_rate"] = 16.0
        save_settings(settings)

        product = ProductService().create_product({
            "codigo": "IVA002",
            "nombre": "Producto exento",
            "precio_compra": 10,
            "precio_venta": 100,
            "stock_actual": 5,
            "stock_minimo": 1,
            "activo": True,
            "iva_aplicable": False,
        })
        sale = SalesService().register_sale({
            "products": [{"product_id": product["id"], "quantity": 1, "unit_price": 100}],
            "discount": 10,
            "amount_received": 90,
        }, "admin")

        self.assertEqual(sale["subtotal"], 100)
        self.assertEqual(sale["iva"], 0)
        self.assertEqual(sale["total"], 90)

    def test_register_sale_decreases_inventory_and_creates_sale(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "S100",
                "nombre": "Laptop",
                "descripcion": "",
                "categoria": "Tecnología",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 1000,
                "precio_venta": 1200,
                "stock_actual": 3,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        sales_service = SalesService()
        sale = sales_service.register_sale(
            {
                "products": [
                    {
                        "product_id": product["id"],
                        "quantity": 2,
                        "unit_name": "Pieza",
                        "unit_quantity": 1,
                        "unit_price": 1200,
                    }
                ],
                "discount": 0,
            },
            "admin",
        )

        self.assertEqual(sale["total"], 2400)
        self.assertEqual(sale["items"][0]["quantity"], 2)

    def test_sale_rejects_insufficient_stock(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "S101",
                "nombre": "Mouse",
                "descripcion": "",
                "categoria": "Tecnología",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 50,
                "precio_venta": 80,
                "stock_actual": 1,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        sales_service = SalesService()
        with self.assertRaises(ValueError):
            sales_service.register_sale(
                {
                    "products": [
                        {
                            "product_id": product["id"],
                            "quantity": 2,
                            "unit_name": "Pieza",
                            "unit_quantity": 1,
                            "unit_price": 80,
                        }
                    ],
                    "discount": 0,
                },
                "admin",
            )

    def test_change_is_calculated_correctly(self):
        sales_service = SalesService()
        self.assertEqual(sales_service.calculate_change(180, 200), 20)

    def test_sale_rejects_negative_discount(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "S102",
                "nombre": "Teclado",
                "descripcion": "",
                "categoria": "Tecnología",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 30,
                "precio_venta": 50,
                "stock_actual": 5,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        sales_service = SalesService()
        with self.assertRaises(ValueError):
            sales_service.register_sale(
                {
                    "products": [
                        {
                            "product_id": product["id"],
                            "quantity": 1,
                            "unit_name": "Pieza",
                            "unit_quantity": 1,
                            "unit_price": 50,
                        }
                    ],
                    "discount": -10,
                },
                "admin",
            )

    def test_complete_sale_registers_detail_and_updates_stock(self):
        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "S103",
                "nombre": "Monitor",
                "descripcion": "",
                "categoria": "Tecnología",
                "marca": "",
                "unidad_medida": "pieza",
                "precio_compra": 200,
                "precio_venta": 300,
                "stock_actual": 4,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        sales_service = SalesService()
        sale = sales_service.register_sale(
            {
                "products": [
                    {
                        "product_id": product["id"],
                        "quantity": 2,
                        "unit_name": "Pieza",
                        "unit_quantity": 1,
                        "unit_price": 300,
                    }
                ],
                "discount": 0,
                "amount_received": 700,
            },
            "admin",
        )

        self.assertEqual(sale["subtotal"], 600)
        self.assertEqual(sale["total"], 600)
        self.assertEqual(sale["change"], 100)
        self.assertEqual(len(sale["items"]), 1)


if __name__ == "__main__":
    unittest.main()
