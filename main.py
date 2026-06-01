import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from login_window import LoginWindow

app = QApplication(sys.argv)
app.setWindowIcon(QIcon("assets/icon.ico"))

window = LoginWindow()
window.show()
sys.exit(app.exec())
