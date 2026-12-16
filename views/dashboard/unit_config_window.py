from PySide6.QtWidgets import (QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from controllers.unit_controller import UnitController


class UnitConfigWindow(QWidget):
    def __init__(self, product_id):
        super().__init__()
        self.product_id = product_id
        self.controller = UnitController(self)
        self.setup_ui()
        self.refresh_units()

    def setup_ui(self):
        self.setWindowTitle("Presentaciones")
        self.resize(700, 450)

        layout = QVBoxLayout(self)
        title = QLabel("Configuración de presentaciones")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        form = QFormLayout()
        self.name_input = QLineEdit()
        self.quantity_input = QLineEdit()
        self.price_input = QLineEdit()
        form.addRow("Nombre", self.name_input)
        form.addRow("Cantidad base", self.quantity_input)
        form.addRow("Precio venta", self.price_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        add_button = QPushButton("Agregar")
        add_button.clicked.connect(self.on_add_unit)
        buttons.addWidget(add_button)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Nombre", "Cantidad base", "Precio venta", "Producto"])
        layout.addWidget(self.table)

    def on_add_unit(self):
        unit_definitions = [{
            "name": self.name_input.text(),
            "quantity_in_base_unit": float(self.quantity_input.text() or 0),
            "sale_price": float(self.price_input.text() or 0),
        }]
        self.controller.save_units(self.product_id, unit_definitions)

    def refresh_units(self):
        units = self.controller.load_units(self.product_id)
        self.table.setRowCount(len(units))
        for row, unit in enumerate(units):
            values = [
                unit.get("name"),
                unit.get("quantity_in_base_unit"),
                unit.get("sale_price"),
                unit.get("product_id"),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)
