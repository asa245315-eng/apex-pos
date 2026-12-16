from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from controllers.sales_controller import SalesController
from controllers.ticket_controller import TicketController
from database.connection import SessionLocal
from models.cash_session import CashSession
from services.product_service import ProductService
from services.tax_service import TaxService


class SalesWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.controller = SalesController(self)
        self.ticket_controller = TicketController(self)
        self.product_service = ProductService()
        self.tax_service = TaxService()
        self.setup_ui()
        self.refresh_sales()

    def setup_ui(self):
        self.setWindowTitle("Ventas")
        self.resize(1000, 700)

        layout = QVBoxLayout(self)
        title = QLabel("Registrar venta")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        form = QFormLayout()
        self.product_code_input = QLineEdit()
        self.product_code_input.setPlaceholderText("Código interno o código de barras")
        self.product_code_input.returnPressed.connect(self.on_add_product)
        self.product_name_input = QLineEdit()
        self.product_name_input.setReadOnly(True)
        self.quantity_input = QLineEdit("1")
        self.unit_price_input = QLineEdit()
        self.unit_price_input.setReadOnly(True)
        self.discount_input = QLineEdit("0")
        self.discount_input.textChanged.connect(self._update_total)
        self.discount_type_input = QComboBox()
        self.discount_type_input.addItems(["fijo", "porcentaje"])
        self.received_input = QLineEdit("0")
        self.received_input.textChanged.connect(self._update_change)
        self.payment_method_input = QComboBox()
        self.payment_method_input.addItems(["efectivo", "tarjeta", "transferencia"])
        form.addRow("Buscar producto", self.product_code_input)
        form.addRow("Nombre", self.product_name_input)
        form.addRow("Cantidad", self.quantity_input)
        form.addRow("Precio unitario", self.unit_price_input)
        form.addRow("Descuento", self.discount_input)
        form.addRow("Tipo descuento", self.discount_type_input)
        form.addRow("Importe recibido", self.received_input)
        form.addRow("Método de pago", self.payment_method_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        search_button = QPushButton("Buscar")
        search_button.clicked.connect(self.on_search)
        add_button = QPushButton("Agregar")
        add_button.clicked.connect(self.on_add_product)
        remove_button = QPushButton("Eliminar")
        remove_button.clicked.connect(self.on_remove_product)
        clear_button = QPushButton("Vaciar")
        clear_button.clicked.connect(self.on_clear_cart)
        sell_button = QPushButton("Confirmar venta")
        sell_button.clicked.connect(self.on_register_sale)
        buttons.addWidget(search_button)
        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        buttons.addWidget(clear_button)
        buttons.addWidget(sell_button)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["Código", "Nombre", "Presentación", "Cantidad", "Precio", "Descuento", "IVA", "Subtotal"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.itemDoubleClicked.connect(self._on_table_double_click)
        layout.addWidget(self.table)

        self.subtotal_label = QLabel("Subtotal: $0.00")
        self.discount_label = QLabel("Descuento: $0.00")
        self.iva_label = QLabel("IVA: $0.00")
        self.total_label = QLabel("Total: $0.00")
        self.total_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(self.subtotal_label)
        layout.addWidget(self.discount_label)
        layout.addWidget(self.iva_label)
        layout.addWidget(self.total_label)
        self.change_label = QLabel("Cambio: $0.00")
        self.change_label.setStyleSheet("font-size: 14px;")
        layout.addWidget(self.change_label)

    def on_search(self):
        term = self.product_code_input.text().strip()
        if not term:
            QMessageBox.critical(self, "Error", "Capture un código o nombre")
            return
        products = self.product_service.search_products(term)
        if products:
            item = products[0]
            self.product_code_input.setText(str(item["codigo"]))
            self.product_name_input.setText(item["nombre"])
            self.unit_price_input.setText(str(item.get("precio_venta", 0)))
            self.quantity_input.setText("1")
            self._update_change()
        else:
            QMessageBox.critical(self, "Error", "Producto no encontrado")

    def on_add_product(self):
        term = self.product_code_input.text().strip()
        if not term:
            QMessageBox.critical(self, "Error", "Capture un código o nombre")
            return

        products = self.product_service.search_products(term)
        if not products:
            QMessageBox.critical(self, "Error", "Producto no encontrado")
            return

        selected = products[0]
        if selected.get("stock_actual", 0) <= 0:
            QMessageBox.critical(self, "Error", "No hay inventario disponible")
            return

        quantity = float(self.quantity_input.text() or 0)
        unit_price_value = self.unit_price_input.text().strip()
        unit_price = float(unit_price_value or selected.get("precio_venta", 0) or 0)
        if quantity <= 0:
            QMessageBox.critical(self, "Error", "La cantidad debe ser mayor que cero")
            return
        if quantity > selected.get("stock_actual", 0):
            QMessageBox.critical(self, "Error", "Stock insuficiente")
            return

        self.unit_price_input.setText(str(unit_price))
        self._append_row(selected, quantity, unit_price)
        self._update_total()
        self.product_code_input.clear()
        self.product_name_input.clear()
        self.quantity_input.setText("1")
        self.product_code_input.setFocus()

    def _append_row(self, product, quantity, unit_price):
        row_count = self.table.rowCount()
        self.table.setRowCount(row_count + 1)
        tax_exempt = not bool(product.get("iva_aplicable", True))
        line_calculation = self.tax_service.calculate_line(unit_price, quantity, 0.0, tax_exempt)
        sub_total = round(quantity * unit_price, 2)

        self.table.setItem(row_count, 0, QTableWidgetItem(product["codigo"]))
        self.table.setItem(row_count, 1, QTableWidgetItem(product["nombre"]))
        self.table.setItem(row_count, 2, QTableWidgetItem("Pieza"))
        self.table.setItem(row_count, 3, QTableWidgetItem(str(quantity)))
        self.table.setItem(row_count, 4, QTableWidgetItem(str(unit_price)))
        self.table.setItem(row_count, 5, QTableWidgetItem("0.00"))
        self.table.setItem(row_count, 6, QTableWidgetItem(f"{line_calculation['iva']:.2f}"))
        self.table.setItem(row_count, 7, QTableWidgetItem(f"{sub_total:.2f}"))
        self.table.item(row_count, 6).setData(Qt.UserRole, 0 if tax_exempt else 1)

    def on_remove_product(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        self.table.removeRow(selected[0].row())
        self._update_total()

    def on_clear_cart(self):
        self.table.setRowCount(0)
        self._update_total()

    def on_register_sale(self):
        products = []
        for row in range(self.table.rowCount()):
            products.append({
                "product_id": self._product_lookup(self.table.item(row, 0).text()),
                "quantity": float(self.table.item(row, 3).text() or 0),
                "unit_name": self.table.item(row, 2).text(),
                "unit_quantity": 1,
                "unit_price": float(self.table.item(row, 4).text() or 0),
            })

        if not products:
            QMessageBox.critical(self, "Error", "La venta no puede estar vacía")
            return

        total = self._calculate_total()
        received = float(self.received_input.text() or 0)
        if self.payment_method_input.currentText() != "efectivo":
            received = total

        session = SessionLocal()
        try:
            cash_session = (
                session.query(CashSession)
                .filter(CashSession.user_name == "admin", CashSession.status == "open")
                .order_by(CashSession.id.desc())
                .first()
            )
        finally:
            session.close()

        if cash_session is None:
            QMessageBox.critical(self, "Error", "Debe abrir una caja antes de registrar la venta")
            return

        sale_data = {
            "products": products,
            "discount": float(self.discount_input.text() or 0),
            "discount_type": self.discount_type_input.currentText(),
            "payment_method": self.payment_method_input.currentText(),
            "amount_received": received,
            "cash_session_id": cash_session.id,
        }
        sale = self.controller.register_sale(sale_data, "admin")
        if sale:
            ticket = self.ticket_controller.generate_ticket(sale['id'])
            received = float(self.received_input.text() or 0)
            change = round(received - total, 2)
            if ticket:
                QMessageBox.information(self, "Venta registrada", f"Venta registrada correctamente.\nFolio: {ticket['folio']}\nCambio: ${change:.2f}\nTicket guardado en PDF y texto.")
            else:
                QMessageBox.information(self, "Venta registrada", f"Venta registrada correctamente.\nFolio: {sale['id']}\nCambio: ${change:.2f}")
            self._reset_form()

    def _reset_form(self):
        self.table.setRowCount(0)
        self.product_code_input.clear()
        self.product_name_input.clear()
        self.quantity_input.setText("1")
        self.unit_price_input.clear()
        self.discount_input.setText("0")
        self.discount_type_input.setCurrentIndex(0)
        self.received_input.setText("0")
        self.payment_method_input.setCurrentText("efectivo")
        self.subtotal_label.setText("Subtotal: $0.00")
        self.discount_label.setText("Descuento: $0.00")
        self.iva_label.setText("IVA: $0.00")
        self.total_label.setText("Total: $0.00")
        self.change_label.setText("Cambio: $0.00")
        self.product_code_input.setFocus()

    def _product_lookup(self, code):
        products = self.product_service.get_all_products()
        for item in products:
            if item["codigo"] == code:
                return item["id"]
        return None

    def _calculate_total(self):
        summary = self._sale_summary()
        return summary["total"] if summary else 0.0

    def _sale_summary(self):
        lines = []
        for row in range(self.table.rowCount()):
            tax_flag = self.table.item(row, 6).data(Qt.UserRole) if self.table.item(row, 6) is not None else 1
            lines.append({
                "quantity": float(self.table.item(row, 3).text() or 0),
                "unit_price": float(self.table.item(row, 4).text() or 0),
                "tax_exempt": int(tax_flag) == 0,
            })
        return self.tax_service.calculate_sale(
            lines,
            float(self.discount_input.text() or 0),
            self.discount_type_input.currentText(),
        ) if lines else {"subtotal": 0.0, "discount": 0.0, "iva": 0.0, "total": 0.0}

    def _update_total(self):
        summary = self._sale_summary()
        self.subtotal_label.setText(f"Subtotal: ${summary['subtotal']:.2f}")
        self.discount_label.setText(f"Descuento: ${summary['discount']:.2f}")
        self.iva_label.setText(f"IVA: ${summary['iva']:.2f}")
        self.total_label.setText(f"Total: ${summary['total']:.2f}")
        self._update_change()

    def _update_change(self):
        try:
            total = self._calculate_total()
            received = float(self.received_input.text() or 0)
            change = self.controller.service.calculate_change(total, received)
            self.change_label.setText(f"Cambio: ${change:.2f}")
        except ValueError:
            self.change_label.setText("Cambio: $0.00")

    def refresh_sales(self):
        self.table.setRowCount(0)
        self.subtotal_label.setText("Subtotal: $0.00")
        self.discount_label.setText("Descuento: $0.00")
        self.iva_label.setText("IVA: $0.00")
        self.total_label.setText("Total: $0.00")
        self._update_total()

    def _on_table_double_click(self, item):
        row = item.row()
        product_code = self.table.item(row, 0).text()
        self.product_code_input.setText(product_code)
        self.on_search()

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)
