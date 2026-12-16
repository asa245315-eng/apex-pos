from PySide6.QtWidgets import QApplication, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget
from PySide6.QtCore import Qt

from controllers.auth_controller import AuthController


class LoginWindow(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.controller = AuthController(self)
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("Apex POS - Inicio de sesión")
        self.resize(360, 220)

        layout = QVBoxLayout(self)
        title = QLabel("Iniciar sesión")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title, alignment=Qt.AlignCenter)

        form = QFormLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Usuario")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.setEchoMode(QLineEdit.Password)
        form.addRow("Usuario", self.username_input)
        form.addRow("Contraseña", self.password_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.login_button = QPushButton("Entrar")
        self.login_button.clicked.connect(self.on_login)
        buttons.addWidget(self.login_button)
        layout.addLayout(buttons)

    def on_login(self):
        self.controller.login(self.username_input.text(), self.password_input.text())

    def show_dashboard(self, user_data):
        from views.dashboard.dashboard_window import DashboardWindow

        self.dashboard = DashboardWindow(user_data)
        self.dashboard.show()
        self.close()

    def show_error(self, message):
        QMessageBox.critical(self, "Error", message)

    def show_login(self):
        self.show()
