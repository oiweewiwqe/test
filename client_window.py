"""Окно клиента - каталог тканей, корзина, оформление заказа, история заказов.

По заданию Швейки клиент может:
  - просматривать каталог тканей
  - добавлять ткани в корзину
  - оформлять заказ с выбором пункта выдачи
  - смотреть свои прошлые заказы
"""
import os
from functools import partial

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication,
    QTabWidget, QTableWidget, QTableWidgetItem, QAbstractItemView, QSpinBox,
    QComboBox, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon

from database import (
    get_products, get_pickup_points,
    client_create_order, get_user_orders
)
from guest_window import build_price_label, highlight_row


class ClientWindow(QWidget):
    def __init__(self, user, login_window=None):
        super().__init__()
        self.user = user
        self.login_window = login_window
        self.cart = []   # [{'product_id', 'name', 'price', 'quantity', 'stock_max'}]

        self.setWindowTitle("ООО Швейка - Клиент")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.setMinimumSize(1100, 650)

        layout = QVBoxLayout(self)

        # Шапка
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Каталог тканей</b>"))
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
        self.tabs.addTab(self._build_catalog_tab(), "Каталог")
        self.tabs.addTab(self._build_cart_tab(), "Корзина")
        self.tabs.addTab(self._build_history_tab(), "Мои заказы")

    def go_back(self):
        if self.login_window:
            self.close()
            self.login_window.show()

    # ---------------- Каталог ----------------
    def _build_catalog_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.catalog_tbl = QTableWidget()
        self.catalog_tbl.setColumnCount(9)
        self.catalog_tbl.setHorizontalHeaderLabels([
            "Фото", "Название", "Категория", "Производитель",
            "Поставщик", "Цена", "Ед.", "На складе", "Действие"
        ])
        self.catalog_tbl.verticalHeader().setDefaultSectionSize(80)
        self.catalog_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.catalog_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.catalog_tbl)

        self.catalog_counter = QLabel("Показано: 0")
        layout.addWidget(self.catalog_counter)

        self.load_catalog()
        return tab

    def load_catalog(self):
        try:
            products = get_products()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить ткани:\n{e}")
            return

        self.catalog_tbl.setRowCount(len(products))
        for i, p in enumerate(products):
            # Фото
            photo_lb = QLabel()
            photo_lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            path = os.path.join("assets", "images", p.get('photo') or "")
            pix = QPixmap(path)
            if pix.isNull():
                pix = QPixmap("assets/picture.png")
            photo_lb.setPixmap(pix.scaled(70, 70, Qt.AspectRatioMode.KeepAspectRatio))
            self.catalog_tbl.setCellWidget(i, 0, photo_lb)

            self.catalog_tbl.setItem(i, 1, QTableWidgetItem(p['name']))
            self.catalog_tbl.setItem(i, 2, QTableWidgetItem(p['category_name']))
            self.catalog_tbl.setItem(i, 3, QTableWidgetItem(p['manufacturer_name']))
            self.catalog_tbl.setItem(i, 4, QTableWidgetItem(p['supplier_name']))
            self.catalog_tbl.setCellWidget(i, 5, build_price_label(p['price'], p['discount']))
            self.catalog_tbl.setItem(i, 6, QTableWidgetItem(p['unit_name']))
            self.catalog_tbl.setItem(i, 7, QTableWidgetItem(str(p['stock_quantity'])))

            # Кнопка "В корзину"
            btn = QPushButton("В корзину")
            if p['stock_quantity'] <= 0:
                btn.setEnabled(False)
                btn.setText("Нет в наличии")
            btn.clicked.connect(partial(self.add_to_cart, p))
            self.catalog_tbl.setCellWidget(i, 8, btn)

            highlight_row(self.catalog_tbl, i, p)

        self.catalog_counter.setText(f"Показано: {len(products)}")

    def add_to_cart(self, product):
        # Цена со скидкой
        price = float(product['price']) * (100 - float(product['discount'] or 0)) / 100

        # Если уже в корзине - увеличить количество
        for item in self.cart:
            if item['product_id'] == product['product_id']:
                if item['quantity'] >= product['stock_quantity']:
                    QMessageBox.information(self, "Внимание",
                                            "На складе больше нет этого товара")
                    return
                item['quantity'] += 1
                self.refresh_cart()
                return

        self.cart.append({
            'product_id': product['product_id'],
            'name': product['name'],
            'price': price,
            'quantity': 1,
            'stock_max': product['stock_quantity'],
        })
        self.refresh_cart()
        QMessageBox.information(self, "Готово", f"Добавлено в корзину: {product['name']}")

    # ---------------- Корзина ----------------
    def _build_cart_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.cart_tbl = QTableWidget()
        self.cart_tbl.setColumnCount(5)
        self.cart_tbl.setHorizontalHeaderLabels(
            ["Название", "Цена за ед.", "Количество", "Сумма", "Действие"]
        )
        self.cart_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.cart_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.cart_tbl)

        self.total_lb = QLabel("Итого: 0 руб")
        self.total_lb.setStyleSheet("font-size: 14pt; font-weight: bold;")
        layout.addWidget(self.total_lb)

        # Пункт выдачи
        point_row = QHBoxLayout()
        point_row.addWidget(QLabel("Пункт выдачи:"))
        self.point_cb = QComboBox()
        for pp in get_pickup_points():
            self.point_cb.addItem(pp['address'], pp['pickup_point_id'])
        point_row.addWidget(self.point_cb, 1)
        layout.addLayout(point_row)

        btn_order = QPushButton("Оформить заказ")
        btn_order.clicked.connect(self.place_order)
        layout.addWidget(btn_order)

        return tab

    def refresh_cart(self):
        self.cart_tbl.setRowCount(len(self.cart))
        total = 0
        for i, item in enumerate(self.cart):
            self.cart_tbl.setItem(i, 0, QTableWidgetItem(item['name']))
            self.cart_tbl.setItem(i, 1, QTableWidgetItem(f"{item['price']:.0f} руб"))

            sb = QSpinBox()
            sb.setRange(1, item['stock_max'])
            sb.setValue(item['quantity'])
            sb.valueChanged.connect(partial(self.update_qty, i))
            self.cart_tbl.setCellWidget(i, 2, sb)

            s = item['quantity'] * item['price']
            total += s
            self.cart_tbl.setItem(i, 3, QTableWidgetItem(f"{s:.0f} руб"))

            btn_del = QPushButton("Удалить")
            btn_del.clicked.connect(partial(self.remove_from_cart, i))
            self.cart_tbl.setCellWidget(i, 4, btn_del)

        self.total_lb.setText(f"Итого: {total:.0f} руб")

    def update_qty(self, idx, new_qty):
        self.cart[idx]['quantity'] = new_qty
        self.refresh_cart()

    def remove_from_cart(self, idx):
        self.cart.pop(idx)
        self.refresh_cart()

    def place_order(self):
        try:
            if not self.cart:
                QMessageBox.warning(self, "Внимание", "Корзина пуста")
                return
            pickup_id = self.point_cb.currentData()
            if not pickup_id:
                QMessageBox.warning(self, "Внимание", "Выберите пункт выдачи")
                return
            order_id = client_create_order(self.user['user_id'], pickup_id, self.cart)
            QMessageBox.information(
                self, "Готово",
                f"Заказ номер {order_id} оформлен.\n"
                f"Дата доставки: через 6 дней."
            )
            self.cart = []
            self.refresh_cart()
            self.load_history()
            self.load_catalog()   # обновим остатки на складе
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось оформить заказ:\n{e}")

    # ---------------- История заказов ----------------
    def _build_history_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.history_tbl = QTableWidget()
        self.history_tbl.setColumnCount(6)
        self.history_tbl.setHorizontalHeaderLabels(
            ["Номер", "Дата заказа", "Дата доставки", "Пункт выдачи", "Сумма", "Статус"]
        )
        self.history_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.history_tbl)

        self.history_counter = QLabel("Заказов: 0")
        layout.addWidget(self.history_counter)

        self.load_history()
        return tab

    def load_history(self):
        try:
            orders = get_user_orders(self.user['user_id'])
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить историю:\n{e}")
            return

        self.history_tbl.setRowCount(len(orders))
        for i, o in enumerate(orders):
            self.history_tbl.setItem(i, 0, QTableWidgetItem(str(o['order_id'])))
            self.history_tbl.setItem(i, 1, QTableWidgetItem(str(o['order_date'])))
            self.history_tbl.setItem(i, 2, QTableWidgetItem(str(o.get('delivery_date') or '-')))
            self.history_tbl.setItem(i, 3, QTableWidgetItem(o.get('pickup_address') or '-'))
            self.history_tbl.setItem(i, 4, QTableWidgetItem(f"{o['total_amount']} руб"))
            self.history_tbl.setItem(i, 5, QTableWidgetItem(o['status']))

        self.history_counter.setText(f"Заказов: {len(orders)}")
