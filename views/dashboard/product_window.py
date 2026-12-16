from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from controllers.product_controller import ProductController


class ProductWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.controller = ProductController(self)
        self.setup_ui()
        self.refresh_products()

    def setup_ui(self):
        self.setWindowTitle("Catálogo de Productos")
        self.resize(1100, 620)

        layout = QVBoxLayout(self)

        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre")
        search_button = QPushButton("Buscar")
        search_button.clicked.connect(self.on_search)
        new_button = QPushButton("Nuevo")
        new_button.clicked.connect(self.on_new)
        edit_button = QPushButton("Editar")
        edit_button.clicked.connect(self.on_edit)
        deactivate_button = QPushButton("Desactivar")
        deactivate_button.clicked.connect(self.on_deactivate)
        update_button = QPushButton("Actualizar")
        update_button.clicked.connect(self.refresh_products)
        units_button = QPushButton("Presentaciones")
        units_button.clicked.connect(self.on_open_units)
        toolbar.addWidget(self.search_input)
        toolbar.addWidget(search_button)
        toolbar.addWidget(new_button)
        toolbar.addWidget(edit_button)
        toolbar.addWidget(deactivate_button)
        toolbar.addWidget(update_button)
        toolbar.addWidget(units_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 11)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Código",
            "Nombre",
            "Descripción",
            "Categoría",
            "Marca",
            "Unidad",
            "Código de barras",
            "Precio Compra",
            "Precio Venta",
            "Stock",
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.table)

        form = QFormLayout()
        self.codigo_input = QLineEdit()
        self.codigo_barras_input = QLineEdit()
        self.nombre_input = QLineEdit()
        self.descripcion_input = QLineEdit()
        self.categoria_input = QLineEdit()
        self.marca_input = QLineEdit()
        self.unidad_input = QLineEdit()
        self.precio_compra_input = QLineEdit()
        self.precio_venta_input = QLineEdit()
        self.stock_actual_input = QLineEdit()
        self.stock_minimo_input = QLineEdit()
        self.iva_aplicable_input = QCheckBox("Producto sujeto a IVA")
        self.iva_aplicable_input.setChecked(True)

        form.addRow("Código", self.codigo_input)
        form.addRow("Código de barras", self.codigo_barras_input)
        form.addRow("Nombre", self.nombre_input)
        form.addRow("Descripción", self.descripcion_input)
        form.addRow("Categoría", self.categoria_input)
        form.addRow("Marca", self.marca_input)
        form.addRow("Unidad", self.unidad_input)
        form.addRow("Precio compra", self.precio_compra_input)
        form.addRow("Precio venta", self.precio_venta_input)
        form.addRow("Stock actual", self.stock_actual_input)
        form.addRow("Stock mínimo", self.stock_minimo_input)
        form.addRow("Impuesto", self.iva_aplicable_input)
        layout.addLayout(form)

    def refresh_products(self):
        products = self.controller.load_products()
        self.table.setRowCount(len(products))
        self.table.setColumnCount(11)
        for row, item in enumerate(products):
            values = [
                item.get("id"),
                item.get("codigo"),
                item.get("nombre"),
                item.get("descripcion"),
                item.get("categoria"),
                item.get("marca"),
                item.get("unidad_medida"),
                item.get("codigo_barras") or "",
                item.get("precio_compra"),
                item.get("precio_venta"),
                item.get("stock_actual"),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def on_new(self):
        data = self._collect_form_data()
        self.controller.on_new(data)

    def on_edit(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        product_id = int(self.table.item(selected[0].row(), 0).text())
        data = self._collect_form_data()
        self.controller.on_edit(product_id, data)

    def on_deactivate(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        product_id = int(self.table.item(selected[0].row(), 0).text())
        self.controller.on_deactivate(product_id)

    def on_search(self):
        products = self.controller.on_search(self.search_input.text())
        self._load_rows(products)

    def on_open_units(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        product_id = int(self.table.item(selected[0].row(), 0).text())
        from views.dashboard.unit_config_window import UnitConfigWindow

        self.units_window = UnitConfigWindow(product_id)
        self.units_window.show()

    def _collect_form_data(self):
        return {
            "codigo": self.codigo_input.text(),
            "codigo_barras": self.codigo_barras_input.text(),
            "nombre": self.nombre_input.text(),
            "descripcion": self.descripcion_input.text(),
            "categoria": self.categoria_input.text(),
            "marca": self.marca_input.text(),
            "unidad_medida": self.unidad_input.text(),
            "precio_compra": float(self.precio_compra_input.text() or 0),
            "precio_venta": float(self.precio_venta_input.text() or 0),
            "stock_actual": float(self.stock_actual_input.text() or 0),
            "stock_minimo": float(self.stock_minimo_input.text() or 0),
            "activo": True,
            "iva_aplicable": self.iva_aplicable_input.isChecked(),
        }

    def _load_rows(self, products):
        self.table.setRowCount(len(products))
        for row, item in enumerate(products):
            values = [
                item.get("id"),
                item.get("codigo"),
                item.get("nombre"),
                item.get("descripcion"),
                item.get("categoria"),
                item.get("marca"),
                item.get("unidad_medida"),
                item.get("codigo_barras") or "",
                item.get("precio_compra"),
                item.get("precio_venta"),
                item.get("stock_actual"),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)
