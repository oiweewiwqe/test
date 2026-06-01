"""Окно менеджера - товары с поиском/фильтром/сортировкой + просмотр заказов."""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication,
    QTabWidget, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon

from database import get_products, get_suppliers, get_orders
from guest_window import build_price_label, highlight_row


class ManagerWindow(QWidget):
    def __init__(self, user, login_window=None):
        super().__init__()
        self.user = user
        self.login_window = login_window
        self.setWindowTitle("ООО Швейка - Менеджер")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.setMinimumSize(1100, 650)

        layout = QVBoxLayout(self)

        # Шапка
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Менеджер</b>"))
        header.addStretch()
        header.addWidget(QLabel(f"Пользователь: {user.get('full_name') or user['username']}"))
        btn_back = QPushButton("Назад")
        btn_back.clicked.connect(self.go_back)
        header.addWidget(btn_back)
        btn_exit = QPushButton("Выход")
        btn_exit.clicked.connect(QApplication.quit)
        header.addWidget(btn_exit)
        layout.addLayout(header)

        # Вкладки
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.tabs.addTab(self._build_products_tab(), "Товары")
        self.tabs.addTab(self._build_orders_tab(), "Заказы")

    def go_back(self):
        if self.login_window:
            self.close()
            self.login_window.show()

    # ---------------- Вкладка "Товары" ----------------
    def _build_products_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # Поиск / фильтр / сортировка
        controls = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск (название, описание, категория, производитель)")
        self.search.textChanged.connect(self.load_products)
        controls.addWidget(self.search, 3)

        self.supplier_cb = QComboBox()
        self.supplier_cb.addItem("Все поставщики", None)
        for s in get_suppliers():
            self.supplier_cb.addItem(s['name'], s['supplier_id'])
        self.supplier_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.supplier_cb, 2)

        self.sort_cb = QComboBox()
        self.sort_cb.addItem("Без сортировки", None)
        self.sort_cb.addItem("Цена по возрастанию", "price_asc")
        self.sort_cb.addItem("Цена по убыванию", "price_desc")
        self.sort_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.sort_cb, 2)

        # Фильтр по размеру скидки (требование задания Швейки)
        self.discount_cb = QComboBox()
        self.discount_cb.addItem("Все диапазоны", None)
        self.discount_cb.addItem("0-9.99%", "low")
        self.discount_cb.addItem("10-14.99%", "mid")
        self.discount_cb.addItem("15% и более", "high")
        self.discount_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.discount_cb, 2)
        layout.addLayout(controls)

        # Таблица
        self.products_tbl = QTableWidget()
        self.products_tbl.setColumnCount(8)
        self.products_tbl.setHorizontalHeaderLabels([
            "Фото", "Название", "Категория", "Производитель",
            "Поставщик", "Цена", "Ед.", "На складе"
        ])
        self.products_tbl.verticalHeader().setDefaultSectionSize(80)
        self.products_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.products_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.products_tbl)

        self.products_counter = QLabel("Показано: 0")
        layout.addWidget(self.products_counter)

        self.load_products()
        return tab

    def load_products(self):
        try:
            products = get_products(
                search=self.search.text().strip() or None,
                supplier_id=self.supplier_cb.currentData(),
                sort=self.sort_cb.currentData(),
                discount_range=self.discount_cb.currentData()
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить товары:\n{e}")
            return

        self.products_tbl.setRowCount(len(products))
        for i, p in enumerate(products):
            photo_lb = QLabel()
            photo_lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            path = os.path.join("assets", "images", p.get('photo') or "")
            pix = QPixmap(path)
            if pix.isNull():
                pix = QPixmap("assets/picture.png")
            photo_lb.setPixmap(pix.scaled(70, 70, Qt.AspectRatioMode.KeepAspectRatio))
            self.products_tbl.setCellWidget(i, 0, photo_lb)

            self.products_tbl.setItem(i, 1, QTableWidgetItem(p['name']))
            self.products_tbl.setItem(i, 2, QTableWidgetItem(p['category_name']))
            self.products_tbl.setItem(i, 3, QTableWidgetItem(p['manufacturer_name']))
            self.products_tbl.setItem(i, 4, QTableWidgetItem(p['supplier_name']))
            self.products_tbl.setCellWidget(i, 5, build_price_label(p['price'], p['discount']))
            self.products_tbl.setItem(i, 6, QTableWidgetItem(p['unit_name']))
            self.products_tbl.setItem(i, 7, QTableWidgetItem(str(p['stock_quantity'])))

            highlight_row(self.products_tbl, i, p)

        self.products_counter.setText(f"Показано: {len(products)}")

    # ---------------- Вкладка "Заказы" ----------------
    def _build_orders_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.orders_tbl = QTableWidget()
        self.orders_tbl.setColumnCount(7)
        self.orders_tbl.setHorizontalHeaderLabels([
            "Номер", "Дата заказа", "Дата доставки", "Клиент",
            "Пункт выдачи", "Сумма", "Статус"
        ])
        self.orders_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.orders_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.orders_tbl)

        self.orders_counter = QLabel("Заказов: 0")
        layout.addWidget(self.orders_counter)

        self.load_orders()
        return tab

    def load_orders(self):
        try:
            orders = get_orders()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить заказы:\n{e}")
            return

        self.orders_tbl.setRowCount(len(orders))
        for i, o in enumerate(orders):
            self.orders_tbl.setItem(i, 0, QTableWidgetItem(str(o['order_id'])))
            self.orders_tbl.setItem(i, 1, QTableWidgetItem(str(o['order_date'])))
            self.orders_tbl.setItem(i, 2, QTableWidgetItem(str(o.get('delivery_date') or '-')))
            self.orders_tbl.setItem(i, 3, QTableWidgetItem(o.get('full_name') or '-'))
            self.orders_tbl.setItem(i, 4, QTableWidgetItem(o.get('pickup_address') or '-'))
            self.orders_tbl.setItem(i, 5, QTableWidgetItem(f"{o['total_amount']} руб"))
            self.orders_tbl.setItem(i, 6, QTableWidgetItem(o['status']))

        self.orders_counter.setText(f"Заказов: {len(orders)}")
