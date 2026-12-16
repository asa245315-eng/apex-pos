import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from database.connection import init_db
from views.login.login_window import LoginWindow


def main():
    init_db()
    app = QApplication(sys.argv)
    window = LoginWindow(app)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
