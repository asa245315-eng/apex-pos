from PySide6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from controllers.inventory_controller import InventoryController


class InventoryWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.controller = InventoryController(self)
        self.setup_ui()
        self.refresh_movements()

    def setup_ui(self):
        self.setWindowTitle("Inventario")
        self.resize(900, 500)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.product_code_input = QLineEdit()
        self.movement_type_input = QComboBox()
        self.movement_type_input.addItems(["entrada", "ajuste"])
        self.quantity_input = QLineEdit()
        self.observations_input = QLineEdit()
        form.addRow("Producto (código)", self.product_code_input)
        form.addRow("Tipo", self.movement_type_input)
        form.addRow("Cantidad", self.quantity_input)
        form.addRow("Observaciones", self.observations_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        save_button = QPushButton("Registrar")
        save_button.clicked.connect(self.on_register)
        buttons.addWidget(save_button)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Producto", "Tipo", "Cantidad", "Usuario", "Fecha"])
        layout.addWidget(self.table)

    def on_register(self):
        data = {
            "product_code": self.product_code_input.text(),
            "movement_type": self.movement_type_input.currentText(),
            "quantity": float(self.quantity_input.text() or 0),
            "observations": self.observations_input.text(),
        }
        self.controller.register_movement(data, "admin")

    def refresh_movements(self):
        movements = self.controller.load_movements()
        self.table.setRowCount(len(movements))
        for row, movement in enumerate(movements):
            values = [
                movement.get("id"),
                movement.get("product_code"),
                movement.get("movement_type"),
                movement.get("quantity"),
                movement.get("user_name"),
                movement.get("created_at"),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)
