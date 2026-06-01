-- =====================================================
--  ООО Швейка - БД для демо-экзамена
-- =====================================================

DROP DATABASE IF EXISTS shveyka_db;
CREATE DATABASE shveyka_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE shveyka_db;

-- -----------------------------------------------------
--  СПРАВОЧНИКИ
-- -----------------------------------------------------

CREATE TABLE Roles (
    role_id INT PRIMARY KEY AUTO_INCREMENT,
    role_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE Categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE Units (
    unit_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(20) NOT NULL
);

CREATE TABLE Manufacturers (
    manufacturer_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE Suppliers (
    supplier_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE PickupPoints (
    pickup_point_id INT PRIMARY KEY AUTO_INCREMENT,
    address VARCHAR(200) NOT NULL
);

-- -----------------------------------------------------
--  ПОЛЬЗОВАТЕЛИ
-- -----------------------------------------------------

CREATE TABLE Users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role_id INT NOT NULL,
    full_name VARCHAR(100),
    FOREIGN KEY (role_id) REFERENCES Roles(role_id)
);

-- -----------------------------------------------------
--  ТКАНИ (товары)
-- -----------------------------------------------------

CREATE TABLE Products (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    article VARCHAR(20),
    name VARCHAR(150) NOT NULL,
    category_id INT NOT NULL,
    manufacturer_id INT NOT NULL,
    supplier_id INT NOT NULL,
    unit_id INT NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    discount DECIMAL(5,2) DEFAULT 0,
    stock_quantity INT DEFAULT 0,
    description TEXT,
    photo VARCHAR(100) DEFAULT 'picture.png',
    FOREIGN KEY (category_id) REFERENCES Categories(category_id),
    FOREIGN KEY (manufacturer_id) REFERENCES Manufacturers(manufacturer_id),
    FOREIGN KEY (supplier_id) REFERENCES Suppliers(supplier_id),
    FOREIGN KEY (unit_id) REFERENCES Units(unit_id)
);

-- -----------------------------------------------------
--  ЗАКАЗЫ
-- -----------------------------------------------------

CREATE TABLE Orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    pickup_point_id INT,
    order_date DATE DEFAULT (CURRENT_DATE),
    delivery_date DATE,
    total_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    status VARCHAR(50) DEFAULT 'Новый',
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (pickup_point_id) REFERENCES PickupPoints(pickup_point_id)
);

CREATE TABLE OrderItems (
    order_item_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
);

-- =====================================================
--  ТЕСТОВЫЕ ДАННЫЕ (из задания Швейки)
-- =====================================================

INSERT INTO Roles (role_name) VALUES
('admin'), ('manager'), ('client'), ('guest');

INSERT INTO Categories (name) VALUES
('Постельные ткани'), ('Детские ткани'), ('Ткани для изделий');

INSERT INTO Units (name) VALUES
('Рулон'), ('шт.');

INSERT INTO Manufacturers (name) VALUES
('БТК Текстиль'), ('Империя ткани'), ('Комильфо'), ('Май Фабрик');

INSERT INTO Suppliers (name) VALUES
('Раута'), ('ООО Афо-Тек'), ('ГК Петров');

-- Пункты выдачи (из файла "Пункты выдачи_import.xlsx")
INSERT INTO PickupPoints (address) VALUES
('344288, г. Кропоткин, ул. Чехова, 1'),
('614164, г. Кропоткин, ул. Степная, 30'),
('394242, г. Кропоткин, ул. Коммунистическая, 43'),
('660540, г. Кропоткин, ул. Солнечная, 25'),
('125837, г. Кропоткин, ул. Шоссейная, 40');

-- Пароли простые: admin/admin, manager/manager, client1/client1, client2/client2
INSERT INTO Users (username, password, role_id, full_name) VALUES
('admin',   'admin',   1, 'Комиссаров Семён Павлович'),
('manager', 'manager', 2, 'Ситников Серапион Фролович'),
('client1', 'client1', 3, 'Якушев Евсей Лукьевич'),
('client2', 'client2', 3, 'Фёдоров Святослав Григорьевич');

-- Ткани (из файла "Товар_import_Ткани.xlsx")
INSERT INTO Products (article, name, category_id, manufacturer_id, supplier_id, unit_id, price, discount, stock_quantity, description, photo) VALUES
('B111C5', 'Поплин "Розовый жемчуг"',          1, 1, 1, 1,  8500,  4,  6, 'Поплин шириной 220 см, крупные цветы чайная роза, бледно-розовая.',     'picture.png'),
('E112C6', 'Муслин "Bej"',                     2, 2, 2, 1, 10500,  3, 13, 'Муслин однотонный шириной 140 см, цвет кофе с молоком.',                  'picture.png'),
('T238C7', 'Муслин "Gri"',                     2, 1, 2, 1,  6500, 16, 12, 'Муслин однотонный шириной 140 см, серый.',                                'picture.png'),
('M112C8', 'Бязь детская "Совята"',            2, 2, 1, 1, 26000, 20, 14, 'Бязь детская шириной 150 см, рисунок совы, цвета бордо/жёлтый/салатовый.', 'picture.png'),
('M294G9', 'Полотно вафельное "8 марта"',      3, 2, 1, 1,  5130,  2,  1, 'Полотно вафельное шириной 50 см, белые розы, розовый.',                   'picture.png'),
('N283K3', 'Сатин "Миндальный" однотонный',    1, 3, 1, 1,  6500,  3,  7, 'Сатин однотонный шириной 250 см, миндаль.',                               'picture.png'),
('L293S9', 'Плюш розовый гладкий',             2, 3, 1, 1, 30000, 25,  2, 'Плюш шириной 180 см, однотонный розовый.',                                'picture.png'),
('K839K3', 'Лён натуральный',                  3, 4, 3, 1,  9800,  0,  8, 'Лён натуральный шириной 150 см, бежевый.',                                'picture.png'),
('S384K2', 'Фланель детская',                  2, 1, 1, 1,  4200, 18,  0, 'Фланель шириной 130 см, мишки, голубой.',                                 'picture.png'),
('M398S9', 'Хлопок "Премиум"',                 1, 3, 2, 1, 12000,  5, 10, 'Хлопок шириной 240 см, белый.',                                           'picture.png');

-- Несколько заказов для админа
INSERT INTO Orders (user_id, pickup_point_id, order_date, delivery_date, total_amount, status) VALUES
(3, 1, '2026-05-22', '2026-05-28', 17000, 'Новый'),
(3, 2, '2026-05-25', '2026-05-31', 10500, 'В обработке'),
(4, 3, '2026-05-26', '2026-06-01', 30000, 'Доставлен');

INSERT INTO OrderItems (order_id, product_id, quantity, price) VALUES
(1, 1, 2,  8500),
(2, 2, 1, 10500),
(3, 7, 1, 30000);
