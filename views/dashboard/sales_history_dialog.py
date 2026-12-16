from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from controllers.sales_history_controller import SalesHistoryController


class HistoryTableItem(QTableWidgetItem):
    def __lt__(self, other):
        left = self.data(Qt.UserRole + 1)
        right = other.data(Qt.UserRole + 1)
        if left is not None and right is not None:
            return left < right
        return self.text() < other.text()


class SalesHistoryDialog(QDialog):
    def __init__(self, service, current_session_id=None, parent=None):
        super().__init__(parent)
        self.controller = SalesHistoryController(service)
        self.current_session_id = current_session_id
        self.setWindowTitle("Historial de ventas")
        self.resize(1000, 620)
        self._build_ui()
        self.refresh_history()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        self.folio_input = QLineEdit()
        self.folio_input.setPlaceholderText("Buscar folio")
        self.date_filter = QComboBox()
        self.date_filter.addItem("Todas las ventas", "all")
        self.date_filter.addItem("Ventas de hoy", "today")
        self.date_filter.addItem("Por fecha", "date")
        self.date_filter.addItem("Sesión actual", "session")
        self.date_input = QDateEdit(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setEnabled(False)
        self.date_filter.currentIndexChanged.connect(
            lambda: self.date_input.setEnabled(self.date_filter.currentData() == "date")
        )
        self.refresh_button = QPushButton("Actualizar")
        filters.addWidget(self.folio_input)
        filters.addWidget(self.date_filter)
        filters.addWidget(self.date_input)
        filters.addWidget(self.refresh_button)
        layout.addLayout(filters)

        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
        self.sales_table = QTableWidget(0, 7)
        self.sales_table.setHorizontalHeaderLabels(
            ["Folio", "Fecha", "Hora", "Usuario", "Total", "Método de pago", "Ticket"]
        )
        self.sales_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.sales_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.sales_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.sales_table.setSortingEnabled(True)
        self.sales_table.doubleClicked.connect(self.open_selected_detail)
        layout.addWidget(self.sales_table)

        actions = QHBoxLayout()
        self.detail_button = QPushButton("Ver detalle")
        self.pdf_button = QPushButton("Ver ticket PDF")
        self.location_button = QPushButton("Abrir ubicación del ticket")
        self.regenerate_button = QPushButton("Regenerar ticket")
        for button in (self.detail_button, self.pdf_button, self.location_button, self.regenerate_button):
            button.setEnabled(False)
            actions.addWidget(button)
        layout.addLayout(actions)

        self.refresh_button.clicked.connect(self.refresh_history)
        self.folio_input.returnPressed.connect(self.refresh_history)
        self.detail_button.clicked.connect(self.open_selected_detail)
        self.pdf_button.clicked.connect(self.open_selected_pdf)
        self.location_button.clicked.connect(self.open_ticket_location)
        self.regenerate_button.clicked.connect(self.regenerate_selected_ticket)
        self.sales_table.itemSelectionChanged.connect(self._update_actions)

    def refresh_history(self):
        mode = self.date_filter.currentData()
        start_date = end_date = None
        session_id = None
        if mode == "today":
            start_date = end_date = datetime.now().date()
        elif mode == "date":
            start_date = end_date = self.date_input.date().toPython()
        elif mode == "session":
            session_id = self.current_session_id
            if session_id is None:
                self.sales_table.setRowCount(0)
                self.status_label.setText(
                    "No hay una sesión de caja actual; selecciona todas las ventas para consultar el historial."
                )
                self._update_actions()
                return

        try:
            sales = self.controller.list_sales(
                folio=self.folio_input.text().strip() or None,
                start_date=start_date,
                end_date=end_date,
                session_id=session_id,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo consultar el historial: {exc}")
            return

        self.sales_table.setSortingEnabled(False)
        self.sales_table.setRowCount(0)
        for sale in sales:
            row = self.sales_table.rowCount()
            self.sales_table.insertRow(row)
            created_at = sale["created_at"] or datetime.now()
            values = [
                sale["folio"],
                created_at.strftime("%d/%m/%Y"),
                created_at.strftime("%H:%M:%S"),
                sale["user_name"],
                f"${sale['total']:.2f}",
                sale["payment_method"],
                "Disponible" if sale["ticket_path"] else "No disponible",
            ]
            for column, value in enumerate(values):
                item = HistoryTableItem(value)
                if column == 0:
                    item.setData(Qt.UserRole, sale["id"])
                elif column == 1:
                    item.setData(Qt.UserRole + 1, created_at)
                elif column == 4:
                    item.setData(Qt.UserRole + 1, sale["total"])
                self.sales_table.setItem(row, column, item)
        self.sales_table.setSortingEnabled(True)
        self.status_label.setText(
            f"{len(sales)} venta(s) encontrada(s)." if sales else "No hay ventas para los filtros seleccionados."
        )
        self._update_actions()

    def _selected_sale_id(self):
        rows = self.sales_table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.sales_table.item(rows[0].row(), 0)
        return item.data(Qt.UserRole) if item else None

    def _update_actions(self):
        sale_id = self._selected_sale_id()
        enabled = sale_id is not None
        self.detail_button.setEnabled(enabled)
        self.pdf_button.setEnabled(enabled)
        self.location_button.setEnabled(enabled)
        self.regenerate_button.setEnabled(
            enabled and self.controller.find_ticket_pdf(sale_id) is None
        )

    def open_selected_detail(self):
        sale_id = self._selected_sale_id()
        if sale_id is None:
            return
        try:
            SaleDetailDialog(self.controller, sale_id, self).exec()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo consultar el detalle: {exc}")

    def open_selected_pdf(self):
        sale_id = self._selected_sale_id()
        if sale_id is None:
            return
        try:
            path = self.controller.find_ticket_pdf(sale_id)
            if path is None:
                QMessageBox.information(
                    self, "Ticket no disponible", "El PDF no existe. Usa 'Regenerar ticket' para reconstruirlo."
                )
                return
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve()))):
                raise OSError("El sistema operativo no pudo abrir el PDF con la aplicación predeterminada")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo abrir el PDF: {exc}")

    def open_ticket_location(self):
        sale_id = self._selected_sale_id()
        if sale_id is None:
            return
        try:
            path = self.controller.find_ticket_pdf(sale_id)
            if path is None:
                QMessageBox.information(self, "Ticket no disponible", "Primero regenera el PDF de esta venta.")
                return
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve().parent))):
                raise OSError("El sistema operativo no pudo abrir la carpeta del ticket")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo abrir la ubicación del ticket: {exc}")

    def regenerate_selected_ticket(self):
        sale_id = self._selected_sale_id()
        if sale_id is None:
            return
        try:
            result = self.controller.regenerate_ticket(sale_id)
            QMessageBox.information(
                self, "Ticket regenerado", f"Folio: {result['folio']}\nPDF: {result['pdf_path']}"
            )
            self.refresh_history()
            self._update_actions()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo regenerar el PDF: {exc}")


class SaleDetailDialog(QDialog):
    def __init__(self, controller, sale_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Detalle de venta")
        self.resize(850, 500)
        detail = controller.get_sale_detail(sale_id)
        layout = QVBoxLayout(self)
        created_at = detail["created_at"]
        if detail["cash_session_id"] is None:
            session_text = "Sin sesión asociada"
        else:
            session_text = (
                f"#{detail['cash_session_id']} ({detail['cash_session_user'] or 'usuario desconocido'}, "
                f"{detail['cash_session_status'] or 'sin registro'})"
            )
        layout.addWidget(QLabel(
            f"Folio: {detail['folio']} | Fecha: {created_at.strftime('%d/%m/%Y %H:%M:%S')} | "
            f"Usuario: {detail['user_name']} | Sesión de caja: {session_text}"
        ))
        table = QTableWidget(0, 7)
        table.setHorizontalHeaderLabels(
            ["Código", "Descripción", "Cantidad", "Precio unitario", "Descuento", "IVA", "Subtotal"]
        )
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for line in detail["items"]:
            row = table.rowCount()
            table.insertRow(row)
            values = [
                line["product_code"], line["description"], f"{line['quantity']:g} {line['unit_name']}",
                f"${line['unit_price']:.2f}", f"${line['discount']:.2f}", f"${line['iva']:.2f}",
                f"${line['line_total']:.2f}",
            ]
            for column, value in enumerate(values):
                table.setItem(row, column, QTableWidgetItem(value))
        layout.addWidget(table)
        layout.addWidget(QLabel(
            f"Subtotal: ${detail['subtotal']:.2f} | Descuento: ${detail['discount']:.2f} | "
            f"IVA: ${detail['iva']:.2f} | Total: ${detail['total']:.2f}"
        ))
        layout.addWidget(QLabel(
            f"Método de pago: {detail['payment_method']} | Importe recibido: ${detail['amount_received']:.2f} | "
            f"Cambio: ${detail['change']:.2f}"
        ))
        close_button = QPushButton("Cerrar")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)