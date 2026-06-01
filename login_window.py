"""Окно входа. После авторизации открывает окно по роли."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon

from database import authenticate


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ООО Швейка - Авторизация")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.setMinimumSize(350, 350)

        layout = QVBoxLayout(self)

        # Логотип
        logo = QLabel()
        pix = QPixmap("assets/logo.png")
        if not pix.isNull():
            logo.setPixmap(pix.scaled(90, 90, Qt.AspectRatioMode.KeepAspectRatio))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)

        title = QLabel("ООО Швейка")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16pt; font-weight: bold;")
        layout.addWidget(title)

        # Форма входа
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Логин:", self.username)
        form.addRow("Пароль:", self.password)
        layout.addLayout(form)

        btn_login = QPushButton("Войти")
        btn_login.clicked.connect(self.do_login)
        layout.addWidget(btn_login)

        btn_guest = QPushButton("Войти как гость")
        btn_guest.clicked.connect(self.do_guest)
        layout.addWidget(btn_guest)

        # Нажатие Enter в поле пароля тоже отправляет форму
        self.password.returnPressed.connect(self.do_login)

    def do_login(self):
        try:
            login = self.username.text().strip()
            pwd = self.password.text()
            if not login or not pwd:
                QMessageBox.warning(self, "Внимание", "Введите логин и пароль")
                return
            users = authenticate(login, pwd)
            if not users:
                QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")
                return
            self.open_for_role(users[0])
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться к базе:\n{e}")

    def do_guest(self):
        from guest_window import GuestWindow
        self.child = GuestWindow(self)
        self.child.show()
        self.hide()

    def open_for_role(self, user):
        role = user['role_name']
        if role == 'admin':
            from admin_window import AdminWindow
            self.child = AdminWindow(user, self)
        elif role == 'manager':
            from manager_window import ManagerWindow
            self.child = ManagerWindow(user, self)
        elif role == 'client':
            from client_window import ClientWindow
            self.child = ClientWindow(user, self)
        else:
            from guest_window import GuestWindow
            self.child = GuestWindow(self)
        self.child.show()
        self.hide()
        self.username.clear()
        self.password.clear()
