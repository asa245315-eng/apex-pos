from PySide6.QtWidgets import QCheckBox, QFormLayout, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from config.settings import load_settings, save_settings


class TaxConfigWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Configuración de IVA")
        self.resize(360, 160)
        settings = load_settings()
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.enabled_input = QCheckBox("IVA habilitado")
        self.enabled_input.setChecked(bool(settings.get("iva_enabled", False)))
        self.rate_input = QLineEdit(str(settings.get("iva_rate", 16.0)))
        form.addRow(self.enabled_input)
        form.addRow("Porcentaje", self.rate_input)
        layout.addLayout(form)
        save_button = QPushButton("Guardar")
        save_button.clicked.connect(self.save)
        layout.addWidget(save_button)

    def save(self):
        try:
            rate = float(self.rate_input.text())
            if rate < 0 or rate > 100:
                raise ValueError
        except ValueError:
            QMessageBox.critical(self, "Error", "El porcentaje debe estar entre 0 y 100")
            return
        settings = load_settings()
        settings["iva_enabled"] = self.enabled_input.isChecked()
        settings["iva_rate"] = rate
        save_settings(settings)
        QMessageBox.information(self, "IVA", "Configuración guardada")