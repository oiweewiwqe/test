import pymysql


def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="root",
        database="shveyka_db",
        cursorclass=pymysql.cursors.DictCursor
    )


def query(sql, params=None, fetch=False):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            if fetch:
                return cur.fetchall()
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


# -------------------------------------------------------
#  АВТОРИЗАЦИЯ
# -------------------------------------------------------

def authenticate(username, password):
    sql = """
        SELECT u.*, r.role_name
        FROM Users u
        JOIN Roles r ON u.role_id = r.role_id
        WHERE username = %s AND password = %s
    """
    return query(sql, (username, password), fetch=True)


# -------------------------------------------------------
#  СПРАВОЧНИКИ
# -------------------------------------------------------

def get_categories():
    return query("SELECT * FROM Categories ORDER BY name", fetch=True)


def get_manufacturers():
    return query("SELECT * FROM Manufacturers ORDER BY name", fetch=True)


def get_suppliers():
    return query("SELECT * FROM Suppliers ORDER BY name", fetch=True)


def get_units():
    return query("SELECT * FROM Units ORDER BY name", fetch=True)


def get_pickup_points():
    return query("SELECT * FROM PickupPoints ORDER BY address", fetch=True)


def get_clients():
    sql = """
        SELECT u.* FROM Users u
        JOIN Roles r ON u.role_id = r.role_id
        WHERE r.role_name = 'client'
        ORDER BY u.full_name
    """
    return query(sql, fetch=True)


# -------------------------------------------------------
#  ТОВАРЫ (просмотр)
# -------------------------------------------------------

def get_products(search=None, supplier_id=None, sort=None, discount_range=None):
    """
    Поиск + фильтр по поставщику + сортировка + фильтр по скидке.
    discount_range: None | 'low' (0-9.99) | 'mid' (10-14.99) | 'high' (>=15)
    """
    sql = """
        SELECT p.*,
               c.name AS category_name,
               m.name AS manufacturer_name,
               s.name AS supplier_name,
               u.name AS unit_name
        FROM Products p
        JOIN Categories    c ON p.category_id     = c.category_id
        JOIN Manufacturers m ON p.manufacturer_id = m.manufacturer_id
        JOIN Suppliers     s ON p.supplier_id     = s.supplier_id
        JOIN Units         u ON p.unit_id         = u.unit_id
        WHERE 1=1
    """
    params = []

    if search:
        sql += """
            AND (p.name LIKE %s OR p.description LIKE %s
                 OR c.name LIKE %s OR m.name LIKE %s)
        """
        like = f"%{search}%"
        params += [like, like, like, like]

    if supplier_id:
        sql += " AND p.supplier_id = %s"
        params.append(supplier_id)

    if discount_range == 'low':
        sql += " AND p.discount >= 0 AND p.discount < 10"
    elif discount_range == 'mid':
        sql += " AND p.discount >= 10 AND p.discount < 15"
    elif discount_range == 'high':
        sql += " AND p.discount >= 15"

    if sort == 'stock_asc':
        sql += " ORDER BY p.stock_quantity ASC"
    elif sort == 'stock_desc':
        sql += " ORDER BY p.stock_quantity DESC"
    elif sort == 'price_asc':
        sql += " ORDER BY p.price ASC"
    elif sort == 'price_desc':
        sql += " ORDER BY p.price DESC"
    else:
        sql += " ORDER BY p.name"

    return query(sql, params if params else None, fetch=True)


def get_product_by_id(product_id):
    rows = query("SELECT * FROM Products WHERE product_id = %s",
                 (product_id,), fetch=True)
    return rows[0] if rows else None


# -------------------------------------------------------
#  ТОВАРЫ — CRUD (админ)
# -------------------------------------------------------

def admin_add_product(name, category_id, manufacturer_id, supplier_id,
                      unit_id, price, discount, stock, description, photo):
    sql = """
        INSERT INTO Products
            (name, category_id, manufacturer_id, supplier_id, unit_id,
             price, discount, stock_quantity, description, photo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    return query(sql, (name, category_id, manufacturer_id, supplier_id,
                       unit_id, price, discount, stock, description, photo))


def admin_update_product(product_id, name, category_id, manufacturer_id,
                         supplier_id, unit_id, price, discount, stock,
                         description, photo):
    sql = """
        UPDATE Products SET
            name = %s, category_id = %s, manufacturer_id = %s,
            supplier_id = %s, unit_id = %s, price = %s, discount = %s,
            stock_quantity = %s, description = %s, photo = %s
        WHERE product_id = %s
    """
    query(sql, (name, category_id, manufacturer_id, supplier_id, unit_id,
                price, discount, stock, description, photo, product_id))


def admin_delete_product(product_id):
    used = query("SELECT COUNT(*) AS cnt FROM OrderItems WHERE product_id = %s",
                 (product_id,), fetch=True)
    if used and used[0]['cnt'] > 0:
        return False
    query("DELETE FROM Products WHERE product_id = %s", (product_id,))
    return True


# -------------------------------------------------------
#  ЗАКАЗЫ — просмотр (доп. поле min_stock для подсветки строк админа)
# -------------------------------------------------------

def get_orders():
    sql = """
        SELECT o.*, u.full_name, pp.address AS pickup_address,
               (SELECT MIN(p.stock_quantity)
                  FROM OrderItems oi
                  JOIN Products p ON oi.product_id = p.product_id
                 WHERE oi.order_id = o.order_id) AS min_stock
        FROM Orders o
        JOIN Users u ON o.user_id = u.user_id
        LEFT JOIN PickupPoints pp ON o.pickup_point_id = pp.pickup_point_id
        ORDER BY o.order_date DESC
    """
    return query(sql, fetch=True)


def get_order_items(order_id):
    sql = """
        SELECT oi.*, p.name AS product_name
        FROM OrderItems oi
        JOIN Products p ON oi.product_id = p.product_id
        WHERE oi.order_id = %s
    """
    return query(sql, (order_id,), fetch=True)


def admin_add_order(user_id, pickup_point_id, delivery_date, status):
    sql = """
        INSERT INTO Orders (user_id, pickup_point_id, delivery_date, status, total_amount)
        VALUES (%s, %s, %s, %s, 0)
    """
    return query(sql, (user_id, pickup_point_id, delivery_date, status))


def admin_update_order(order_id, pickup_point_id, delivery_date, status):
    sql = """
        UPDATE Orders SET pickup_point_id = %s, delivery_date = %s, status = %s
        WHERE order_id = %s
    """
    query(sql, (pickup_point_id, delivery_date, status, order_id))


def admin_delete_order(order_id):
    query("DELETE FROM Orders WHERE order_id = %s", (order_id,))


# -------------------------------------------------------
#  ЗАКАЗ КЛИЕНТА (корзина -> заказ)
# -------------------------------------------------------

def client_create_order(user_id, pickup_point_id, cart):
    """
    cart - список: [{'product_id': X, 'quantity': N, 'price': P_со_скидкой}, ...]
    Дата доставки = сегодня + 6 дней.
    """
    from datetime import date, timedelta
    total = sum(item['quantity'] * item['price'] for item in cart)
    delivery = date.today() + timedelta(days=6)

    order_id = query(
        """INSERT INTO Orders (user_id, pickup_point_id, order_date,
                                delivery_date, total_amount, status)
           VALUES (%s, %s, CURRENT_DATE, %s, %s, 'Новый')""",
        (user_id, pickup_point_id, delivery, total)
    )

    for item in cart:
        query(
            """INSERT INTO OrderItems (order_id, product_id, quantity, price)
               VALUES (%s, %s, %s, %s)""",
            (order_id, item['product_id'], item['quantity'], item['price'])
        )
        query(
            "UPDATE Products SET stock_quantity = stock_quantity - %s WHERE product_id = %s",
            (item['quantity'], item['product_id'])
        )
    return order_id


def get_user_orders(user_id):
    sql = """
        SELECT o.*, pp.address AS pickup_address
        FROM Orders o
        LEFT JOIN PickupPoints pp ON o.pickup_point_id = pp.pickup_point_id
        WHERE o.user_id = %s
        ORDER BY o.order_date DESC
    """
    return query(sql, (user_id,), fetch=True)
