"""Окно гостя - просмотр каталога без поиска/фильтрации/сортировки."""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QColor, QBrush, QIcon

from database import get_products


class GuestWindow(QWidget):
    def __init__(self, login_window=None):
        super().__init__()
        self.login_window = login_window
        self.setWindowTitle("ООО Швейка - Гость")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.setMinimumSize(1000, 600)

        layout = QVBoxLayout(self)

        # Шапка: заголовок + ФИО + кнопки
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Каталог товаров</b>"))
        header.addStretch()
        header.addWidget(QLabel("Пользователь: Гость"))
        btn_back = QPushButton("Назад")
        btn_back.clicked.connect(self.go_back)
        header.addWidget(btn_back)
        btn_exit = QPushButton("Выход")
        btn_exit.clicked.connect(QApplication.quit)
        header.addWidget(btn_exit)
        layout.addLayout(header)

        # Таблица товаров
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Фото", "Название", "Категория", "Производитель",
            "Поставщик", "Цена", "Ед.", "На складе"
        ])
        self.table.verticalHeader().setDefaultSectionSize(80)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        self.counter = QLabel("Показано: 0")
        layout.addWidget(self.counter)

        self.load_products()

    def go_back(self):
        if self.login_window:
            self.close()
            self.login_window.show()

    def load_products(self):
        try:
            products = get_products()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить товары:\n{e}")
            return

        self.table.setRowCount(len(products))
        for i, p in enumerate(products):
            # Фото
            photo_lb = QLabel()
            photo_lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            path = os.path.join("assets", "images", p.get('photo') or "")
            pix = QPixmap(path)
            if pix.isNull():
                pix = QPixmap("assets/picture.png")
            photo_lb.setPixmap(pix.scaled(70, 70, Qt.AspectRatioMode.KeepAspectRatio))
            self.table.setCellWidget(i, 0, photo_lb)

            self.table.setItem(i, 1, QTableWidgetItem(p['name']))
            self.table.setItem(i, 2, QTableWidgetItem(p['category_name']))
            self.table.setItem(i, 3, QTableWidgetItem(p['manufacturer_name']))
            self.table.setItem(i, 4, QTableWidgetItem(p['supplier_name']))

            # Цена с учётом скидки (HTML в QLabel)
            self.table.setCellWidget(i, 5, build_price_label(p['price'], p['discount']))

            self.table.setItem(i, 6, QTableWidgetItem(p['unit_name']))
            self.table.setItem(i, 7, QTableWidgetItem(str(p['stock_quantity'])))

            highlight_row(self.table, i, p)

        self.counter.setText(f"Показано: {len(products)}")


# ----------------------------------------------------------
# Вспомогательные функции (используются и в client_window,
# и в manager_window — но дублируются ради простоты понимания)
# ----------------------------------------------------------

def build_price_label(price, discount):
    """Возвращает QLabel с ценой. Если есть скидка - старая зачёркнута красным."""
    price = float(price)
    discount = float(discount or 0)
    lb = QLabel()
    lb.setTextFormat(Qt.TextFormat.RichText)
    if discount > 0:
        final = price * (100 - discount) / 100
        lb.setText(
            f"<span style='color:red; text-decoration:line-through;'>"
            f"{price:.0f} руб</span><br>"
            f"<b>{final:.0f} руб</b>"
        )
    else:
        lb.setText(f"<b>{price:.0f} руб</b>")
    return lb


def highlight_row(table, row, product):
    """Подсветка строки по условиям задания."""
    bg = None
    fg = None
    if product['stock_quantity'] == 0:
        bg = QColor("#87CEEB")        # голубой - нет на складе
    elif float(product['discount'] or 0) > 15:
        bg = QColor("#2E8B57")        # зелёный - большая скидка
        fg = QColor("white")
    if bg is None:
        return
    for col in range(table.columnCount()):
        item = table.item(row, col)
        if item is not None:
            item.setBackground(QBrush(bg))
            if fg:
                item.setForeground(QBrush(fg))
