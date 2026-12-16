from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class DashboardWindow(QWidget):
    def __init__(self, user_data):
        super().__init__()
        self.user_data = user_data
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("Apex POS - Dashboard")
        self.resize(600, 400)

        layout = QVBoxLayout(self)
        title = QLabel("Apex POS")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title, alignment=Qt.AlignCenter)

        user_label = QLabel(f"Usuario conectado: {self.user_data.get('username', 'desconocido')}")
        layout.addWidget(user_label, alignment=Qt.AlignCenter)

        date_label = QLabel(f"Fecha: {datetime.now().strftime('%d/%m/%Y')}")
        layout.addWidget(date_label, alignment=Qt.AlignCenter)

        time_label = QLabel(f"Hora: {datetime.now().strftime('%H:%M:%S')}")
        layout.addWidget(time_label, alignment=Qt.AlignCenter)

        products_button = QPushButton("Productos")
        products_button.clicked.connect(self.open_products_window)
        layout.addWidget(products_button, alignment=Qt.AlignCenter)

        inventory_button = QPushButton("Inventario")
        inventory_button.clicked.connect(self.open_inventory_window)
        layout.addWidget(inventory_button, alignment=Qt.AlignCenter)

        sales_button = QPushButton("Ventas")
        sales_button.clicked.connect(self.open_sales_window)
        layout.addWidget(sales_button, alignment=Qt.AlignCenter)

        cash_button = QPushButton("Caja")
        cash_button.clicked.connect(self.open_cash_window)
        layout.addWidget(cash_button, alignment=Qt.AlignCenter)

        tax_button = QPushButton("Configuración de IVA")
        tax_button.clicked.connect(self.open_tax_window)
        layout.addWidget(tax_button, alignment=Qt.AlignCenter)

    def open_products_window(self):
        from views.dashboard.product_window import ProductWindow

        self.products_window = ProductWindow()
        self.products_window.show()

    def open_inventory_window(self):
        from views.dashboard.inventory_window import InventoryWindow

        self.inventory_window = InventoryWindow()
        self.inventory_window.show()

    def open_sales_window(self):
        from views.dashboard.sales_window import SalesWindow

        self.sales_window = SalesWindow()
        self.sales_window.show()

    def open_cash_window(self):
        from views.dashboard.cash_window import CashWindow

        self.cash_window = CashWindow(self.user_data.get("username", ""))
        self.cash_window.show()

    def open_tax_window(self):
        from views.dashboard.tax_config_window import TaxConfigWindow

        self.tax_window = TaxConfigWindow()
        self.tax_window.show()
