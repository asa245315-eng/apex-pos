from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from controllers.cash_controller import CashController
from repositories.cash_repository import CashRepository
from repositories.sale_repository import SaleRepository
from services.cash_service import CashService
from services.sales_history_service import SalesHistoryService
from services.ticket_service import TicketService
from database.connection import SessionLocal
from views.dashboard.sales_history_dialog import SalesHistoryDialog


class CashWindow(QDialog):
    def __init__(self, user_name, parent=None):
        super().__init__(parent)
        self.user_name = user_name
        self.session = SessionLocal()
        self.cash_repository = CashRepository(self.session)
        self.cash_service = CashService(self.cash_repository)
        self.cash_controller = CashController(self.cash_service)
        self.sales_history_service = SalesHistoryService(
            SaleRepository(self.session), TicketService()
        )
        self.setWindowTitle("Caja registradora")
        self.resize(600, 520)
        self._build_ui()
        self._refresh_state()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        self.status_label = QLabel("Estado: verificando...")
        layout.addWidget(self.status_label)

        self.session_label = QLabel("")
        layout.addWidget(self.session_label)

        form = QFormLayout()
        self.opening_amount_input = QLineEdit()
        self.opening_amount_input.setPlaceholderText("Monto inicial")
        self.counted_amount_input = QLineEdit()
        self.counted_amount_input.setPlaceholderText("Monto contado al cerrar")
        form.addRow("Monto inicial", self.opening_amount_input)
        form.addRow("Monto contado", self.counted_amount_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.open_button = QPushButton("Abrir caja")
        self.close_button = QPushButton("Cerrar caja")
        self.cut_button = QPushButton("Generar corte")
        self.refresh_button = QPushButton("Actualizar")
        self.sales_history_button = QPushButton("Historial de ventas")
        buttons.addWidget(self.open_button)
        buttons.addWidget(self.close_button)
        buttons.addWidget(self.cut_button)
        buttons.addWidget(self.refresh_button)
        buttons.addWidget(self.sales_history_button)
        layout.addLayout(buttons)

        self.open_button.clicked.connect(self.open_register)
        self.close_button.clicked.connect(self.close_register)
        self.cut_button.clicked.connect(self.generate_cut)
        self.refresh_button.clicked.connect(self._refresh_state)
        self.sales_history_button.clicked.connect(self.open_sales_history)

        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(["Fecha", "Tipo", "Usuario", "Monto", "Notas"])
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.history_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.history_table)

    def _refresh_state(self):
        open_session = self.cash_controller.get_current_session(self.user_name)
        closed_session = self.cash_controller.get_last_closed_session(self.user_name)

        if open_session:
            self.status_label.setText(f"Caja abierta: {open_session.user_name}")
            self.session_label.setText(
                f"Apertura: ${open_session.opening_amount:.2f} | Esperado: ${open_session.expected_amount:.2f}"
            )
            self.open_button.setEnabled(False)
            self.close_button.setEnabled(True)
            self.cut_button.setEnabled(False)
            self._refresh_history(open_session.id)
        else:
            self.open_button.setEnabled(True)
            self.close_button.setEnabled(False)
            if closed_session:
                self.status_label.setText(f"Última caja cerrada: {closed_session.user_name}")
                self.session_label.setText(
                    f"Cierre: ${closed_session.counted_amount:.2f} | Diferencia: ${closed_session.difference:.2f}"
                )
                self.cut_button.setEnabled(True)
                self._refresh_history(closed_session.id)
            else:
                self.status_label.setText("Sin caja abierta")
                self.session_label.setText("")
                self.cut_button.setEnabled(False)
                self.history_table.setRowCount(0)

    def open_register(self):
        try:
            opening_amount = float(self.opening_amount_input.text() or 0)
            self.cash_controller.open_register(self.user_name, opening_amount)
            QMessageBox.information(self, "Éxito", "Caja abierta correctamente")
            self._refresh_state()
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

    def close_register(self):
        try:
            session = self.cash_controller.get_current_session(self.user_name)
            if not session:
                raise ValueError("No hay una caja abierta")
            counted_amount = float(self.counted_amount_input.text() or 0)
            self.cash_controller.close_register(session.id, counted_amount)
            QMessageBox.information(self, "Éxito", "Caja cerrada correctamente")
            self._refresh_state()
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

    def generate_cut(self):
        try:
            closed_session = self.cash_controller.get_last_closed_session(self.user_name)
            if not closed_session:
                raise ValueError("No existe una caja cerrada para generar el corte")
            report = self.cash_controller.generate_cut_report(closed_session.id)
            QMessageBox.information(
                self,
                "Corte generado",
                f"Corte generado correctamente. PDF: {report['pdf_path']}",
            )
            self._refresh_state()
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

    def open_sales_history(self):
        current_session = self.cash_controller.get_current_session(self.user_name)
        dialog = SalesHistoryDialog(
            self.sales_history_service,
            current_session_id=current_session.id if current_session else None,
            parent=self,
        )
        dialog.exec()

    def _refresh_history(self, session_id):
        movements = self.cash_controller.get_session_history(session_id)
        self.history_table.setRowCount(len(movements))
        for row, movement in enumerate(movements):
            self.history_table.setItem(row, 0, QTableWidgetItem(str(movement.created_at)))
            self.history_table.setItem(row, 1, QTableWidgetItem(movement.movement_type))
            self.history_table.setItem(row, 2, QTableWidgetItem(movement.user_name))
            self.history_table.setItem(row, 3, QTableWidgetItem(f"{movement.amount:.2f}"))
            self.history_table.setItem(row, 4, QTableWidgetItem(movement.notes or ""))

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)
