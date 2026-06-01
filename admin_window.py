"""Окно администратора - CRUD товаров и заказов.

Формы добавления/редактирования сделаны прямо здесь как два QDialog класса:
ProductDialog и OrderDialog.
"""
import os
import shutil
from functools import partial

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication,
    QTabWidget, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QDoubleSpinBox, QSpinBox, QFileDialog, QDateEdit
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QPixmap, QIcon, QColor, QBrush

from database import (
    get_products, admin_delete_product, get_suppliers,
    get_orders, admin_delete_order,
    get_categories, get_manufacturers, get_units, get_clients, get_pickup_points,
    admin_add_product, admin_update_product,
    admin_add_order, admin_update_order
)

IMAGES_DIR = os.path.join("assets", "images")
STATUSES = ["Новый", "В обработке", "Доставлен", "Отменён"]


# =====================================================================
#                     ОКНО АДМИНИСТРАТОРА
# =====================================================================

class AdminWindow(QWidget):
    def __init__(self, user, login_window=None):
        super().__init__()
        self.user = user
        self.login_window = login_window
        self.setWindowTitle("ООО Швейка - Администратор")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.setMinimumSize(1100, 650)

        layout = QVBoxLayout(self)

        # Шапка
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Администратор</b>"))
        header.addStretch()
        header.addWidget(QLabel(f"Пользователь: {user.get('full_name') or user['username']}"))
        btn_back = QPushButton("Назад")
        btn_back.clicked.connect(self.go_back)
        header.addWidget(btn_back)
        btn_exit = QPushButton("Выход")
        btn_exit.clicked.connect(QApplication.quit)
        header.addWidget(btn_exit)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.tabs.addTab(self._build_products_tab(), "Товары")
        self.tabs.addTab(self._build_orders_tab(), "Заказы")

    def go_back(self):
        if self.login_window:
            self.close()
            self.login_window.show()

    # ============================================================
    #                       ТОВАРЫ
    # ============================================================
    def _build_products_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # Действия
        actions = QHBoxLayout()
        btn_add = QPushButton("Добавить товар")
        btn_add.clicked.connect(self.add_product)
        actions.addWidget(btn_add)
        actions.addStretch()
        layout.addLayout(actions)

        # Поиск / фильтр / сортировка
        controls = QHBoxLayout()
        self.p_search = QLineEdit()
        self.p_search.setPlaceholderText("Поиск")
        self.p_search.textChanged.connect(self.load_products)
        controls.addWidget(self.p_search, 3)

        self.p_supplier_cb = QComboBox()
        self.p_supplier_cb.addItem("Все поставщики", None)
        for s in get_suppliers():
            self.p_supplier_cb.addItem(s['name'], s['supplier_id'])
        self.p_supplier_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.p_supplier_cb, 2)

        self.p_sort_cb = QComboBox()
        self.p_sort_cb.addItem("Без сортировки", None)
        self.p_sort_cb.addItem("Цена по возрастанию", "price_asc")
        self.p_sort_cb.addItem("Цена по убыванию", "price_desc")
        self.p_sort_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.p_sort_cb, 2)

        # Фильтр по размеру скидки (по заданию Швейки)
        self.p_discount_cb = QComboBox()
        self.p_discount_cb.addItem("Все диапазоны", None)
        self.p_discount_cb.addItem("0-9.99%", "low")
        self.p_discount_cb.addItem("10-14.99%", "mid")
        self.p_discount_cb.addItem("15% и более", "high")
        self.p_discount_cb.currentIndexChanged.connect(self.load_products)
        controls.addWidget(self.p_discount_cb, 2)
        layout.addLayout(controls)

        # Таблица
        self.products_tbl = QTableWidget()
        self.products_tbl.setColumnCount(8)
        self.products_tbl.setHorizontalHeaderLabels([
            "ID", "Название", "Категория", "Производитель",
            "Поставщик", "Цена", "На складе", "Действия"
        ])
        self.products_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.products_tbl.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.products_tbl)

        self.products_counter = QLabel("Товаров: 0")
        layout.addWidget(self.products_counter)

        self.load_products()
        return tab

    def load_products(self):
        try:
            products = get_products(
                search=self.p_search.text().strip() or None,
                supplier_id=self.p_supplier_cb.currentData(),
                sort=self.p_sort_cb.currentData(),
                discount_range=self.p_discount_cb.currentData()
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить товары:\n{e}")
            return

        self.products_tbl.setRowCount(len(products))
        for i, p in enumerate(products):
            self.products_tbl.setItem(i, 0, QTableWidgetItem(str(p['product_id'])))
            self.products_tbl.setItem(i, 1, QTableWidgetItem(p['name']))
            self.products_tbl.setItem(i, 2, QTableWidgetItem(p['category_name']))
            self.products_tbl.setItem(i, 3, QTableWidgetItem(p['manufacturer_name']))
            self.products_tbl.setItem(i, 4, QTableWidgetItem(p['supplier_name']))
            self.products_tbl.setItem(i, 5, QTableWidgetItem(f"{p['price']} руб"))
            self.products_tbl.setItem(i, 6, QTableWidgetItem(str(p['stock_quantity'])))

            cell = QWidget()
            box = QHBoxLayout(cell)
            box.setContentsMargins(0, 0, 0, 0)
            btn_edit = QPushButton("Изменить")
            btn_edit.clicked.connect(partial(self.edit_product, p))
            btn_del = QPushButton("Удалить")
            btn_del.clicked.connect(partial(self.delete_product, p))
            box.addWidget(btn_edit)
            box.addWidget(btn_del)
            self.products_tbl.setCellWidget(i, 7, cell)

        self.products_counter.setText(f"Товаров: {len(products)}")

    def add_product(self):
        dlg = ProductDialog(self)
        if dlg.exec():
            self.load_products()

    def edit_product(self, product):
        dlg = ProductDialog(self, product)
        if dlg.exec():
            self.load_products()

    def delete_product(self, product):
        ok = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить товар \"{product['name']}\"?"
        )
        if ok != QMessageBox.StandardButton.Yes:
            return
        try:
            if not admin_delete_product(product['product_id']):
                QMessageBox.warning(self, "Невозможно",
                                    "Товар присутствует в заказе и не может быть удалён")
                return
            self.load_products()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить:\n{e}")

    # ============================================================
    #                       ЗАКАЗЫ
    # ============================================================
    def _build_orders_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        actions = QHBoxLayout()
        btn_add = QPushButton("Добавить заказ")
        btn_add.clicked.connect(self.add_order)
        actions.addWidget(btn_add)
        actions.addStretch()
        layout.addLayout(actions)

        self.orders_tbl = QTableWidget()
        self.orders_tbl.setColumnCount(8)
        self.orders_tbl.setHorizontalHeaderLabels([
            "Номер", "Дата заказа", "Дата доставки", "Клиент",
            "Пункт выдачи", "Сумма", "Статус", "Действия"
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

            cell = QWidget()
            box = QHBoxLayout(cell)
            box.setContentsMargins(0, 0, 0, 0)
            btn_edit = QPushButton("Изменить")
            btn_edit.clicked.connect(partial(self.edit_order, o))
            btn_del = QPushButton("Удалить")
            btn_del.clicked.connect(partial(self.delete_order, o))
            box.addWidget(btn_edit)
            box.addWidget(btn_del)
            self.orders_tbl.setCellWidget(i, 7, cell)

            # Подсветка строки заказа (требование задания Швейки):
            #   все товары в наличии > 3 - бирюзовый #20b2aa
            #   хоть одного нет на складе - оранжевый #ff8c00
            min_stock = o.get('min_stock')
            bg = None
            if min_stock is not None:
                if min_stock == 0:
                    bg = QColor("#ff8c00")
                elif min_stock > 3:
                    bg = QColor("#20b2aa")
            if bg is not None:
                for col in range(7):
                    item = self.orders_tbl.item(i, col)
                    if item:
                        item.setBackground(QBrush(bg))

        self.orders_counter.setText(f"Заказов: {len(orders)}")

    def add_order(self):
        dlg = OrderDialog(self)
        if dlg.exec():
            self.load_orders()

    def edit_order(self, order):
        dlg = OrderDialog(self, order)
        if dlg.exec():
            self.load_orders()

    def delete_order(self, order):
        ok = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить заказ номер {order['order_id']}?"
        )
        if ok != QMessageBox.StandardButton.Yes:
            return
        try:
            admin_delete_order(order['order_id'])
            self.load_orders()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить:\n{e}")


# =====================================================================
#       ФОРМА ТОВАРА (добавление/редактирование) с загрузкой фото
# =====================================================================

class ProductDialog(QDialog):
    def __init__(self, parent=None, product=None):
        super().__init__(parent)
        self.product = product
        self.photo_filename = (product or {}).get('photo') or 'picture.png'

        self.setWindowTitle("Редактирование товара" if product else "Добавление товара")
        self.setMinimumSize(450, 600)
        self.setModal(True)
        os.makedirs(IMAGES_DIR, exist_ok=True)

        layout = QVBoxLayout(self)

        # Превью фото
        self.photo_lb = QLabel()
        self.photo_lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_lb.setMinimumHeight(140)
        layout.addWidget(self.photo_lb)
        btn_photo = QPushButton("Загрузить или заменить фото")
        btn_photo.clicked.connect(self.choose_photo)
        layout.addWidget(btn_photo)

        form = QFormLayout()
        if product:
            form.addRow("ID:", QLabel(str(product['product_id'])))

        self.name_le = QLineEdit()
        form.addRow("Название:", self.name_le)

        self.category_cb = QComboBox()
        for c in get_categories():
            self.category_cb.addItem(c['name'], c['category_id'])
        form.addRow("Категория:", self.category_cb)

        self.manuf_cb = QComboBox()
        for m in get_manufacturers():
            self.manuf_cb.addItem(m['name'], m['manufacturer_id'])
        form.addRow("Производитель:", self.manuf_cb)

        self.supplier_cb = QComboBox()
        for s in get_suppliers():
            self.supplier_cb.addItem(s['name'], s['supplier_id'])
        form.addRow("Поставщик:", self.supplier_cb)

        self.unit_cb = QComboBox()
        for u in get_units():
            self.unit_cb.addItem(u['name'], u['unit_id'])
        form.addRow("Ед. измерения:", self.unit_cb)

        self.price_sb = QDoubleSpinBox()
        self.price_sb.setRange(0, 9999999)
        self.price_sb.setDecimals(2)
        form.addRow("Цена (руб):", self.price_sb)

        self.stock_sb = QSpinBox()
        self.stock_sb.setRange(0, 999999)
        form.addRow("На складе:", self.stock_sb)

        self.discount_sb = QDoubleSpinBox()
        self.discount_sb.setRange(0, 100)
        self.discount_sb.setSuffix(" %")
        form.addRow("Скидка:", self.discount_sb)

        self.desc_te = QTextEdit()
        self.desc_te.setFixedHeight(70)
        form.addRow("Описание:", self.desc_te)

        layout.addLayout(form)

        btns = QHBoxLayout()
        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_save)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

        self._fill_form()

    def _fill_form(self):
        self._show_photo()
        if not self.product:
            return
        p = self.product
        self.name_le.setText(p['name'])
        self.price_sb.setValue(float(p['price']))
        self.stock_sb.setValue(int(p['stock_quantity']))
        self.discount_sb.setValue(float(p.get('discount') or 0))
        self.desc_te.setPlainText(p.get('description') or '')
        self._select(self.category_cb, p.get('category_id'))
        self._select(self.manuf_cb,    p.get('manufacturer_id'))
        self._select(self.supplier_cb, p.get('supplier_id'))
        self._select(self.unit_cb,     p.get('unit_id'))

    @staticmethod
    def _select(cb, value):
        idx = cb.findData(value)
        if idx >= 0:
            cb.setCurrentIndex(idx)

    def _show_photo(self):
        path = os.path.join(IMAGES_DIR, self.photo_filename)
        pix = QPixmap(path)
        if pix.isNull():
            pix = QPixmap("assets/picture.png")
        self.photo_lb.setPixmap(pix.scaled(280, 180, Qt.AspectRatioMode.KeepAspectRatio))

    def choose_photo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите фото", "", "Изображения (*.png *.jpg *.jpeg *.bmp)"
        )
        if not path:
            return
        try:
            name = os.path.basename(path)
            shutil.copy2(path, os.path.join(IMAGES_DIR, name))
            self.photo_filename = name
            self._show_photo()
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить фото:\n{e}")

    def save(self):
        try:
            name = self.name_le.text().strip()
            if not name:
                QMessageBox.warning(self, "Внимание", "Введите название товара")
                return
            args = (
                name,
                self.category_cb.currentData(),
                self.manuf_cb.currentData(),
                self.supplier_cb.currentData(),
                self.unit_cb.currentData(),
                self.price_sb.value(),
                self.discount_sb.value(),
                self.stock_sb.value(),
                self.desc_te.toPlainText().strip(),
                self.photo_filename,
            )
            if self.product:
                admin_update_product(self.product['product_id'], *args)
            else:
                admin_add_product(*args)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{e}")


# =====================================================================
#       ФОРМА ЗАКАЗА (добавление/редактирование)
# =====================================================================

class OrderDialog(QDialog):
    def __init__(self, parent=None, order=None):
        super().__init__(parent)
        self.order = order
        self.setWindowTitle("Редактирование заказа" if order else "Добавление заказа")
        self.setMinimumSize(420, 320)
        self.setModal(True)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        if order:
            form.addRow("Номер заказа:", QLabel(str(order['order_id'])))
            form.addRow("Дата заказа:", QLabel(str(order['order_date'])))

        self.client_cb = QComboBox()
        for c in get_clients():
            self.client_cb.addItem(c['full_name'] or c['username'], c['user_id'])
        form.addRow("Клиент:", self.client_cb)

        self.point_cb = QComboBox()
        self.point_cb.addItem("Не указан", None)
        for pp in get_pickup_points():
            self.point_cb.addItem(pp['address'], pp['pickup_point_id'])
        form.addRow("Пункт выдачи:", self.point_cb)

        self.delivery_de = QDateEdit()
        self.delivery_de.setCalendarPopup(True)
        self.delivery_de.setDate(QDate.currentDate().addDays(6))
        form.addRow("Дата доставки:", self.delivery_de)

        self.status_cb = QComboBox()
        self.status_cb.addItems(STATUSES)
        form.addRow("Статус:", self.status_cb)

        layout.addLayout(form)

        btns = QHBoxLayout()
        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_save)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

        self._fill_form()

    def _fill_form(self):
        if not self.order:
            return
        o = self.order
        idx = self.client_cb.findData(o['user_id'])
        if idx >= 0:
            self.client_cb.setCurrentIndex(idx)
        idx = self.point_cb.findData(o.get('pickup_point_id'))
        if idx >= 0:
            self.point_cb.setCurrentIndex(idx)
        if o.get('delivery_date'):
            d = o['delivery_date']
            self.delivery_de.setDate(QDate(d.year, d.month, d.day))
        if o.get('status'):
            i = self.status_cb.findText(o['status'])
            if i >= 0:
                self.status_cb.setCurrentIndex(i)

    def save(self):
        try:
            user_id = self.client_cb.currentData()
            point_id = self.point_cb.currentData()
            delivery = self.delivery_de.date().toPyDate()
            status = self.status_cb.currentText()
            if self.order:
                admin_update_order(self.order['order_id'], point_id, delivery, status)
            else:
                admin_add_order(user_id, point_id, delivery, status)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{e}")
