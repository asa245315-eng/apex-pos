import sys
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QPushButton

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database import connection
from models.inventory_movement import InventoryMovement
from models.sale import Sale
from models.sale_detail import SaleDetail
from models.product import Product
from repositories.cash_repository import CashRepository
from repositories.sale_repository import SaleRepository
from services.cash_service import CashService
from services.sales_history_service import SalesHistoryService
from services.ticket_service import TicketService
from views.dashboard.cash_window import CashWindow
from views.dashboard.sales_history_dialog import SalesHistoryDialog


class SalesHistoryTests(unittest.TestCase):
    def setUp(self):
        self.ticket_temp = tempfile.TemporaryDirectory(prefix="apex-ticket-history-")
        self.addCleanup(self.ticket_temp.cleanup)
        ticket_root = Path(self.ticket_temp.name)
        self._restore_env("APEX_POS_TICKETS_PATH")
        self._restore_env("APEX_POS_LEGACY_TICKETS_PATH")
        os.environ["APEX_POS_TICKETS_PATH"] = str(ticket_root / "tickets")
        os.environ["APEX_POS_LEGACY_TICKETS_PATH"] = str(ticket_root / "reports")

        connection.reset_database()
        self.session = connection.SessionLocal()
        self.cash_repository = CashRepository(self.session)
        self.cash_service = CashService(self.cash_repository)
        self.open_cash = self.cash_service.open_register("cashier-a", 50)
        self.closed_cash = self.cash_service.open_register("cashier-b", 20)
        self.cash_service.close_register(self.closed_cash.id, 20)

        product = Product(
            codigo="HIST-1", nombre="Articulo historico", precio_compra=5,
            precio_venta=99, stock_actual=10, stock_minimo=1, activo=True
        )
        self.session.add(product)
        self.session.flush()
        old_sale = Sale(
            user_name="cashier-b", cash_session_id=self.closed_cash.id,
            subtotal=90, discount=10, discount_type="fixed", iva=14.4,
            total=104.4, payment_method="tarjeta", amount_received=110,
            change=5.6, created_at=datetime.now() - timedelta(days=2),
        )
        current_sale = Sale(
            user_name="cashier-a", cash_session_id=self.open_cash.id,
            subtotal=99, discount=0, iva=15.84, total=114.84,
            payment_method="efectivo", amount_received=120, change=5.16,
        )
        self.session.add_all([old_sale, current_sale])
        self.session.flush()
        self.session.add(SaleDetail(
            sale_id=old_sale.id, product_id=product.id, quantity=1,
            unit_name="Pieza", unit_quantity=1, unit_price=99,
            line_total=99, discount=9, discount_type="fixed", iva_rate=16, iva=14.4,
        ))
        self.session.commit()
        self.old_sale_id = old_sale.id
        self.current_sale_id = current_sale.id
        self.service = SalesHistoryService(SaleRepository(self.session))
        self.ticket_service = self.service.ticket_service

    def _restore_env(self, name):
        original = os.environ.get(name)
        self.addCleanup(self._set_env, name, original)

    @staticmethod
    def _set_env(name, value):
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value

    def tearDown(self):
        self.session.close()

    def test_lists_sales_and_filters_by_folio(self):
        count_before = self.session.query(Sale).count()
        self.assertEqual(len(self.service.list_sales()), 2)
        result = self.service.list_sales(folio=f"V-{self.old_sale_id:06d}")
        self.assertEqual([sale["id"] for sale in result], [self.old_sale_id])
        self.assertEqual(self.session.query(Sale).count(), count_before)

    def test_filters_by_date_and_cash_session(self):
        today = datetime.now().date()
        result = self.service.list_sales(start_date=today, end_date=today, session_id=self.open_cash.id)
        self.assertEqual([sale["id"] for sale in result], [self.current_sale_id])
        self.assertEqual(self.service.list_sales(session_id=self.closed_cash.id)[0]["id"], self.old_sale_id)

    def test_detail_uses_persisted_sale_values_and_product_identity(self):
        detail = self.service.get_sale_detail(self.old_sale_id)
        self.assertEqual(detail["total"], 104.4)
        self.assertEqual(detail["iva"], 14.4)
        self.assertEqual(detail["cash_session_id"], self.closed_cash.id)
        self.assertEqual(detail["items"][0]["description"], "Articulo historico")
        self.assertEqual(detail["items"][0]["unit_price"], 99)

    def test_finds_pdf_in_new_ticket_location(self):
        sale = self.session.query(Sale).filter_by(id=self.old_sale_id).one()
        pdf_path = Path(self.ticket_service._base_ticket_dir(sale.created_at)) / f"V-{sale.id:06d}.pdf"
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_path.write_bytes(b"new-pdf")

        self.assertEqual(self.ticket_service.find_pdf_path(sale.id), pdf_path)

    def test_finds_historical_pdf_without_overwriting_it(self):
        sale = self.session.query(Sale).filter_by(id=self.old_sale_id).one()
        legacy_path = Path(os.environ["APEX_POS_LEGACY_TICKETS_PATH"]) / f"ticket_{sale.id}.pdf"
        legacy_path.parent.mkdir(parents=True, exist_ok=True)
        legacy_path.write_bytes(b"historical-pdf")

        ticket = self.ticket_service.generate_ticket(sale.id)

        self.assertEqual(Path(ticket["pdf_path"]), legacy_path)
        self.assertEqual(legacy_path.read_bytes(), b"historical-pdf")

    def test_regeneration_preserves_folio_and_does_not_change_sales_or_stock(self):
        sale_count = self.session.query(Sale).count()
        movement_count = self.session.query(InventoryMovement).count()
        stock_before = self.session.query(Product).filter_by(codigo="HIST-1").one().stock_actual

        result = self.ticket_service.regenerate_ticket(self.old_sale_id)

        self.session.expire_all()
        stock_after = self.session.query(Product).filter_by(codigo="HIST-1").one().stock_actual
        self.assertEqual(result["folio"], f"V-{self.old_sale_id:06d}")
        self.assertTrue(Path(result["pdf_path"]).is_file())
        self.assertEqual(self.session.query(Sale).count(), sale_count)
        self.assertEqual(self.session.query(InventoryMovement).count(), movement_count)
        self.assertEqual(stock_after, stock_before)

    def test_missing_sale_cannot_be_regenerated(self):
        with self.assertRaisesRegex(ValueError, "Venta inexistente"):
            self.ticket_service.regenerate_ticket(999999)

    def test_cash_window_exposes_sales_history(self):
        app = QApplication.instance() or QApplication([])
        with patch("views.dashboard.cash_window.SessionLocal", connection.SessionLocal):
            window = CashWindow("cashier-a")
        self.addCleanup(window.close)
        self.assertTrue(any(
            isinstance(button, QPushButton) and button.text() == "Historial de ventas"
            for button in window.findChildren(QPushButton)
        ))
        app.processEvents()

    def test_pdf_button_opens_ticket_with_default_handler(self):
        app = QApplication.instance() or QApplication([])
        sale = self.session.query(Sale).filter_by(id=self.old_sale_id).one()
        pdf_path = Path(self.ticket_service._base_ticket_dir(sale.created_at)) / f"V-{sale.id:06d}.pdf"
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_path.write_bytes(b"ticket-pdf")
        dialog = SalesHistoryDialog(self.service, self.open_cash.id)
        self.addCleanup(dialog.close)
        self._select_sale(dialog, sale.id)

        with patch("views.dashboard.sales_history_dialog.QDesktopServices.openUrl", return_value=True) as open_url:
            dialog.open_selected_pdf()

        self.assertEqual(open_url.call_count, 1)
        self.assertEqual(Path(open_url.call_args.args[0].toLocalFile()).resolve(), pdf_path.resolve())
        app.processEvents()

    def test_pdf_open_error_is_reported(self):
        app = QApplication.instance() or QApplication([])
        sale = self.session.query(Sale).filter_by(id=self.old_sale_id).one()
        pdf_path = Path(self.ticket_service._base_ticket_dir(sale.created_at)) / f"V-{sale.id:06d}.pdf"
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_path.write_bytes(b"ticket-pdf")
        dialog = SalesHistoryDialog(self.service, self.open_cash.id)
        self.addCleanup(dialog.close)
        self._select_sale(dialog, sale.id)

        with patch("views.dashboard.sales_history_dialog.QDesktopServices.openUrl", return_value=False), \
                patch("views.dashboard.sales_history_dialog.QMessageBox.critical") as show_error:
            dialog.open_selected_pdf()

        show_error.assert_called_once()
        self.assertIn("No se pudo abrir el PDF", show_error.call_args.args[2])
        app.processEvents()

    @staticmethod
    def _select_sale(dialog, sale_id):
        for row in range(dialog.sales_table.rowCount()):
            item = dialog.sales_table.item(row, 0)
            if item.data(0x0100) == sale_id:
                dialog.sales_table.selectRow(row)
                return
        raise AssertionError(f"Venta {sale_id} no aparece en el historial")


if __name__ == "__main__":
    unittest.main()