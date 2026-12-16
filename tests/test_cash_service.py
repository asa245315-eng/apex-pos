import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import get_database_path, load_settings, save_settings
from database.connection import SessionLocal, reset_database
from repositories.cash_repository import CashRepository
from services.cash_service import CashService
from services.sales_service import SalesService
from services.product_service import ProductService


class CashServiceTests(unittest.TestCase):
    def setUp(self):
        self.original_reports_path = os.environ.get("APEX_POS_REPORTS_PATH")
        self.test_reports = tempfile.mkdtemp(prefix="apexpos-reports-")
        os.environ["APEX_POS_REPORTS_PATH"] = self.test_reports
        reset_database()
        settings = load_settings()
        settings["iva_enabled"] = False
        settings["iva_rate"] = 16.0
        save_settings(settings)

    def tearDown(self):
        reset_database()
        if self.original_reports_path is None:
            os.environ.pop("APEX_POS_REPORTS_PATH", None)
        else:
            os.environ["APEX_POS_REPORTS_PATH"] = self.original_reports_path
        settings = load_settings()
        settings["iva_enabled"] = False
        settings["iva_rate"] = 16.0
        save_settings(settings)

    def test_uses_isolated_settings_and_database(self):
        temp_dir = Path(tempfile.mkdtemp(prefix="apexpos-test-"))
        settings_path = temp_dir / "settings.json"
        db_path = temp_dir / "apex_pos.db"
        original_env = {
            key: os.environ.get(key)
            for key in ("APEX_POS_SETTINGS_PATH", "APEX_POS_DATABASE_PATH")
        }
        self.addCleanup(self._restore_test_environment, original_env)
        os.environ["APEX_POS_SETTINGS_PATH"] = str(settings_path)
        os.environ["APEX_POS_DATABASE_PATH"] = str(db_path)

        self.assertFalse(settings_path.exists())
        save_settings({"business_name": "Test Business"})
        self.assertTrue(settings_path.exists())
        self.assertEqual(Path(get_database_path()), db_path.resolve())
        self.assertFalse(db_path.exists())

    @staticmethod
    def _restore_test_environment(original_env):
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_open_and_close_register_updates_status(self):
        repository = CashRepository(SessionLocal())
        service = CashService(repository)

        session = service.open_register("admin", 100.0, "Inicio de turno")
        self.assertEqual(session.status, "open")

        closed = service.close_register(session.id, 160.0, "Cierre de turno")
        self.assertEqual(closed.status, "closed")
        self.assertEqual(closed.user_name, "admin")
        self.assertAlmostEqual(closed.difference, 60.0)
        repository.session.close()
        self.assertEqual(closed.status, "closed")
        self.assertEqual(closed.user_name, "admin")
        self.assertAlmostEqual(closed.difference, 60.0)

    def test_generate_cut_report_creates_pdf(self):
        repository = CashRepository(SessionLocal())
        service = CashService(repository)
        session = service.open_register("admin", 50.0, "Inicio")

        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "C100",
                "nombre": "Test Product",
                "descripcion": "",
                "categoria": "Prueba",
                "marca": "Marca",
                "unidad_medida": "pieza",
                "precio_compra": 10,
                "precio_venta": 100,
                "stock_actual": 10,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        sales_service = SalesService()
        sales_service.register_sale(
            {
                "products": [
                    {
                        "product_id": product["id"],
                        "quantity": 1,
                        "unit_name": "Pieza",
                        "unit_quantity": 1,
                        "unit_price": 100,
                    }
                ],
                "discount": 0,
                "amount_received": 100,
                "cash_session_id": session.id,
            },
            "admin",
        )

        service.close_register(session.id, 150.0, "Cierre de prueba")
        report = service.generate_cut_report(session.id)
        self.assertTrue(Path(report["pdf_path"]).exists())
        self.assertEqual(report["summary"]["total_sales"], 100.0)
        repository.session.close()

    def test_sale_is_linked_to_open_cash_session_and_decreases_stock(self):
        repository = CashRepository(SessionLocal())
        service = CashService(repository)
        session = service.open_register("admin", 50.0, "Inicio")

        product_service = ProductService()
        product = product_service.create_product(
            {
                "codigo": "C200",
                "nombre": "Producto sesión",
                "descripcion": "",
                "categoria": "Prueba",
                "marca": "Marca",
                "unidad_medida": "pieza",
                "precio_compra": 20,
                "precio_venta": 100,
                "stock_actual": 5,
                "stock_minimo": 1,
                "activo": True,
            }
        )

        settings = load_settings()
        settings["iva_enabled"] = True
        settings["iva_rate"] = 16.0
        save_settings(settings)

        sales_service = SalesService()
        sale = sales_service.register_sale(
            {
                "products": [
                    {
                        "product_id": product["id"],
                        "quantity": 2,
                        "unit_name": "Pieza",
                        "unit_quantity": 1,
                        "unit_price": 100,
                    }
                ],
                "discount": 0,
                "amount_received": 232,
                "cash_session_id": session.id,
            },
            "admin",
        )

        self.assertEqual(sale["cash_session_id"], session.id)
        self.assertEqual(len(repository.get_sales_for_session(session.id)), 1)
        updated_product = product_service.search_products("C200")[0]
        self.assertEqual(updated_product["stock_actual"], 3)
        repository.session.close()


if __name__ == "__main__":
    unittest.main()
