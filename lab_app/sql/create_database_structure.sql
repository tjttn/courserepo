-- =====================================================
-- SQL-скрипт создания структуры базы данных
-- Информационная система "Полуавтоматическая парковка"
-- =====================================================

-- Подключение к базе данных (выполнить перед запуском скрипта)
-- \c lab;

-- =====================================================
-- 1. Удаление существующих таблиц (для чистой установки)
-- =====================================================

DROP TABLE IF EXISTS parking_extensions CASCADE;
DROP TABLE IF EXISTS notifications CASCADE;
DROP TABLE IF EXISTS parking_process CASCADE;
DROP TABLE IF EXISTS parking_space CASCADE;
DROP TABLE IF EXISTS fine CASCADE;
DROP TABLE IF EXISTS parking_fine CASCADE;
DROP TABLE IF EXISTS barrier CASCADE;
DROP TABLE IF EXISTS parking CASCADE;
DROP TABLE IF EXISTS auto CASCADE;
DROP TABLE IF EXISTS driver CASCADE;
DROP TABLE IF EXISTS inspector CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS control_cam CASCADE;

-- =====================================================
-- 2. Создание таблиц
-- =====================================================

-- 2.1. Таблица водителей
CREATE TABLE driver (
    driver_id SERIAL PRIMARY KEY,
    full_name CHARACTER(128) NOT NULL,
    phone_number CHARACTER(11),
    time_ballance NUMERIC DEFAULT 0,
    money_balance NUMERIC DEFAULT 0
);

-- 2.2. Таблица автомобилей
CREATE TABLE auto (
    car_number CHARACTER(9) NOT NULL PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    fine_time TIME WITHOUT TIME ZONE,
    CONSTRAINT fk_auto_owns_driver FOREIGN KEY (driver_id) REFERENCES driver(driver_id) ON UPDATE CASCADE ON DELETE SET NULL
);

-- 2.3. Таблица инспекторов
CREATE TABLE inspector (
    inspector_id SERIAL PRIMARY KEY,
    inspector_full_name CHARACTER VARYING(128)
);

-- 2.4. Таблица парковок
CREATE TABLE parking (
    parking_id SERIAL PRIMARY KEY,
    parking_adress CHARACTER VARYING(256),
    "free-places" INTEGER
);

-- 2.5. Таблица адресов для штрафов
CREATE TABLE parking_fine (
    parking_fine_adress CHARACTER VARYING(512) NOT NULL PRIMARY KEY
);

-- 2.6. Таблица штрафов
CREATE TABLE fine (
    fine_id SERIAL PRIMARY KEY,
    driver_id INTEGER,
    parking_fine_adress CHARACTER VARYING(512),
    inspector_id INTEGER,
    par_parking_process_id INTEGER,
    parking_process_id INTEGER,
    fine_status CHARACTER VARYING(512),
    why_fine CHARACTER VARYING(512) NOT NULL,
    fine_cost MONEY,
    CONSTRAINT fk_fine_get_driver FOREIGN KEY (driver_id) REFERENCES driver(driver_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_fine_include_parking_ FOREIGN KEY (parking_fine_adress) REFERENCES parking_fine(parking_fine_adress) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_fine_confirms_inspecto FOREIGN KEY (inspector_id) REFERENCES inspector(inspector_id) ON UPDATE CASCADE ON DELETE SET NULL
);

-- 2.7. Таблица камер контроля
CREATE TABLE control_cam (
    cam_id SERIAL PRIMARY KEY
);

-- 2.8. Таблица шлагбаумов
CREATE TABLE barrier (
    parking_id INTEGER NOT NULL,
    scanning_driver_id SERIAL NOT NULL,
    qr_scan_time TIME WITHOUT TIME ZONE,
    CONSTRAINT pk_barrier PRIMARY KEY (parking_id, scanning_driver_id),
    CONSTRAINT fk_barrier_controls__parking FOREIGN KEY (parking_id) REFERENCES parking(parking_id) ON UPDATE CASCADE ON DELETE CASCADE
);

-- 2.9. Таблица парковочных мест
CREATE TABLE parking_space (
    parking_id INTEGER NOT NULL,
    parking_space_number INTEGER NOT NULL,
    cam_id INTEGER,
    parking_space_status CHARACTER(8),
    CONSTRAINT pk_parking_space PRIMARY KEY (parking_id, parking_space_number),
    CONSTRAINT fk_parking__include_i_parking FOREIGN KEY (parking_id) REFERENCES parking(parking_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_parking__checked_b_control_ FOREIGN KEY (cam_id) REFERENCES control_cam(cam_id) ON UPDATE CASCADE ON DELETE SET NULL
);

-- 2.10. Таблица процессов парковки
CREATE TABLE parking_process (
    parking_process_id SERIAL PRIMARY KEY,
    car_number CHARACTER(9) NOT NULL,
    parking_id INTEGER NOT NULL,
    parking_space_number INTEGER NOT NULL,
    bar_parking_id INTEGER,
    scanning_driver_id INTEGER,
    start_parking_time TIME WITHOUT TIME ZONE,
    end_parking_time2 TIME WITHOUT TIME ZONE,
    CONSTRAINT fk_parking__is_involv_auto FOREIGN KEY (car_number) REFERENCES auto(car_number) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_parking__use_parking_ FOREIGN KEY (parking_id, parking_space_number) REFERENCES parking_space(parking_id, parking_space_number) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_parking__controls__barrier FOREIGN KEY (bar_parking_id, scanning_driver_id) REFERENCES barrier(parking_id, scanning_driver_id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

-- 2.11. Таблица уведомлений
CREATE TABLE notifications (
    notification_id SERIAL PRIMARY KEY,
    driver_id INTEGER,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT notifications_driver_id_fkey FOREIGN KEY (driver_id) REFERENCES driver(driver_id)
);

-- 2.12. Таблица продлений парковки
CREATE TABLE parking_extensions (
    extension_id SERIAL PRIMARY KEY,
    parking_process_id INTEGER,
    extended_minutes INTEGER,
    cost MONEY,
    extended_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT parking_extensions_parking_process_id_fkey FOREIGN KEY (parking_process_id) REFERENCES parking_process(parking_process_id)
);

-- 2.13. Таблица пользователей системы
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username CHARACTER VARYING(50) NOT NULL UNIQUE,
    password CHARACTER VARYING(255) NOT NULL,
    role CHARACTER VARYING(20) NOT NULL,
    driver_id INTEGER,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    inspector_id INTEGER,
    CONSTRAINT users_role_check CHECK (((role)::text = ANY ((ARRAY['dispatcher'::CHARACTER VARYING, 'inspector'::CHARACTER VARYING, 'driver'::CHARACTER VARYING])::text[]))),
    CONSTRAINT users_driver_id_fkey FOREIGN KEY (driver_id) REFERENCES driver(driver_id) ON DELETE CASCADE,
    CONSTRAINT users_inspector_id_fkey FOREIGN KEY (inspector_id) REFERENCES inspector(inspector_id)
);

-- =====================================================
-- 3. Создание индексов для оптимизации запросов
-- =====================================================

-- Индекс для поиска по статусу штрафа
CREATE INDEX idx_fine_status ON fine(fine_status);

-- Индекс для поиска по водителю в таблице штрафов
CREATE INDEX idx_fine_driver ON fine(driver_id);

-- Индекс для поиска по ФИО водителя
CREATE INDEX idx_driver_full_name ON driver(full_name);

-- Индекс для поиска парковок по адресу
CREATE INDEX idx_parking_address ON parking(parking_adress);

-- Индекс для поиска по статусу парковочного места
CREATE INDEX idx_parking_space_status ON parking_space(parking_space_status);

-- Индекс для поиска по автомобилю в процессах парковки
CREATE INDEX idx_parking_process_car ON parking_process(car_number);

-- Индекс для поиска по дате создания уведомлений
CREATE INDEX idx_notifications_created ON notifications(created_at);

-- Составной индекс для отчётов
CREATE INDEX idx_report_driver_auto ON auto(driver_id, car_number);

-- =====================================================
-- 4. Создание пользовательских представлений
-- =====================================================

-- Представление: Активные штрафы
CREATE OR REPLACE VIEW active_fines AS
SELECT f.fine_id, d.full_name, f.parking_fine_adress, 
       f.fine_status, f.fine_cost, f.why_fine
FROM fine f
JOIN driver d ON d.driver_id = f.driver_id
WHERE f.fine_status IN ('ожидает оплаты', 'на рассмотрении');

-- Представление: Сводка по водителям для диспетчера
CREATE OR REPLACE VIEW driver_summary AS
SELECT d.driver_id, d.full_name, d.phone_number, d.time_ballance, d.money_balance,
       COUNT(f.fine_id) as fines_count,
       SUM(CASE WHEN f.fine_status = 'ожидает оплаты' THEN f.fine_cost::numeric ELSE 0 END) as unpaid_amount
FROM driver d
LEFT JOIN fine f ON d.driver_id = f.driver_id
GROUP BY d.driver_id, d.full_name, d.phone_number, d.time_ballance, d.money_balance;

-- =====================================================
-- 5. Вставка тестовых данных (опционально)
-- =====================================================

-- Инспекторы
INSERT INTO inspector (inspector_id, inspector_full_name) VALUES
(1, 'Смирнов Андрей Павлович'),
(2, 'Орлов Максим Игоревич'),
(3, 'Фёдорова Елена Николаевна'),
(10, 'Системный инспектор')
ON CONFLICT (inspector_id) DO NOTHING;

-- Камеры контроля
INSERT INTO control_cam (cam_id) VALUES (1), (2), (3)
ON CONFLICT (cam_id) DO NOTHING;

-- Парковки
INSERT INTO parking (parking_id, parking_adress, "free-places") VALUES
(1, 'г. Москва, ул. Тверская, д. 10', 20),
(2, 'г. Москва, ул. Арбат, д. 5', 15),
(3, 'г. Москва, пр-т Мира, д. 50', 30),
(4, 'г. Москва, ул. Пушкина, д. 5', 5),
(5, 'г. Москва, ул. Шоссейная, д. 9', 25),
(8, 'г. Липецк, ул. Московская 30', 200),
(9, 'г. Липецк, ул. Политехническая 7', 5)
ON CONFLICT (parking_id) DO NOTHING;

-- Адреса для штрафов
INSERT INTO parking_fine (parking_fine_adress) VALUES
('г. Москва, ул. Тверская, д. 10'),
('г. Москва, ул. Арбат, д. 5'),
('г. Москва, пр-т Мира, д. 50'),
('г. Москва, ул. Пушкина, д. 5'),
('г. Москва, ул. Шоссейная, д. 9'),
('г. Липецк, ул. Политехническая 9')
ON CONFLICT (parking_fine_adress) DO NOTHING;

-- Водители
INSERT INTO driver (driver_id, full_name, phone_number, time_ballance, money_balance) VALUES
(1, 'Иванов Иван Иванович', '79990000001', 5, 114000),
(2, 'Петров Пётр Сергеевич', '79990000002', 1250, 450),
(3, 'Сидорова Анна Викторовна', '79990000003', 250, 1400),
(4, 'Кузнецов Алексей Дмитриевич', '79990000004', 100, 1280),
(5, 'Гуров Сергей Андреевич', '79990000005', 60, 300),
(7, 'Жданов Михаил Сергеевич', '79046918156', 9552, 1503250)
ON CONFLICT (driver_id) DO NOTHING;

-- Автомобили
INSERT INTO auto (car_number, driver_id, fine_time) VALUES
('А123ВС777', 1, '00:30:00'),
('В456КМ777', 2, '01:00:00'),
('Е789ОР777', 3, '00:45:00'),
('К321МН777', 4, '02:00:00'),
('C699CP48 ', 5, '00:00:01'),
('P699CK48 ', 7, NULL)
ON CONFLICT (car_number) DO NOTHING;

-- Парковочные места
INSERT INTO parking_space (parking_id, parking_space_number, cam_id, parking_space_status)
SELECT p.parking_id, s.n, 
       CASE WHEN s.n % 3 = 1 THEN 2 ELSE CASE WHEN s.n % 3 = 2 THEN 3 ELSE 1 END END,
       'free'
FROM parking p
CROSS JOIN generate_series(1, 20) s(n)
ON CONFLICT (parking_id, parking_space_number) DO NOTHING;

-- Пользователи
INSERT INTO users (user_id, username, password, role, driver_id, inspector_id) VALUES
(8, 'tjttn', 'tjttn2122', 'driver', 7, NULL),
(9, 'dispatcher', '123', 'dispatcher', NULL, NULL),
(10, 'inspector', '123', 'inspector', NULL, 10),
(11, 'rykov', 'rykov', 'driver', 8, NULL),
(12, 'ivanov', 'ivanov123', 'driver', 1, NULL)
ON CONFLICT (user_id) DO NOTHING;

-- Шлагбаумы
INSERT INTO barrier (parking_id, scanning_driver_id, qr_scan_time) VALUES
(1, 1, '09:00:00'),
(2, 2, '10:00:00'),
(3, 3, '11:00:00')
ON CONFLICT (parking_id, scanning_driver_id) DO NOTHING;

-- Процессы парковки
INSERT INTO parking_process (parking_process_id, car_number, parking_id, parking_space_number, bar_parking_id, scanning_driver_id, start_parking_time, end_parking_time2) VALUES
(1, 'А123ВС777', 1, 1, 1, 1, '08:10:00', '09:10:00'),
(2, 'В456КМ777', 1, 1, 1, 1, '08:10:00', '09:10:00'),
(3, 'Е789ОР777', 1, 1, 1, 1, '08:10:00', '09:10:00'),
(4, 'К321МН777', 1, 1, 1, 1, '08:10:00', '09:10:00')
ON CONFLICT (parking_process_id) DO NOTHING;

-- Штрафы
INSERT INTO fine (fine_id, driver_id, parking_fine_adress, inspector_id, fine_status, why_fine, fine_cost) VALUES
(104, 1, 'г. Москва, ул. Тверская, д. 10', NULL, 'ожидает оплаты', 'Превышение разрешённой скорости на парковке', 750),
(105, 1, 'г. Москва, пр-т Мира, д. 50', 10, 'оплачен', 'Парковка на месте для инвалидов', 1200),
(106, 1, 'г. Москва, ул. Арбат, д. 5', NULL, 'ожидает оплаты', 'Остановка в запрещённом месте', 2000),
(107, 1, 'г. Москва, ул. Пушкина, д. 5', NULL, 'ожидает оплаты', 'Превышение времени парковки', 2500),
(108, 1, 'г. Москва, ул. Шоссейная, д. 9', NULL, 'ожидает оплаты', 'Неправильная парковка (вне разметки)', 3000),
(109, 1, 'г. Москва, ул. Тверская, д. 10', NULL, 'на рассмотрении', 'Создание помех другим ТС', 3500),
(110, 1, 'г. Москва, пр-т Мира, д. 50', NULL, 'ожидает оплаты', 'Парковка на газоне', 4000),
(111, 1, 'г. Москва, ул. Арбат, д. 5', NULL, 'ожидает оплаты', 'Игнорирование знаков парковки', 4500),
(112, 1, 'г. Москва, ул. Пушкина, д. 5', NULL, 'оплачен', 'Парковка в зоне погрузки', 4800),
(113, 1, 'г. Москва, ул. Шоссейная, д. 9', NULL, 'на рассмотрении', 'Повторное нарушение правил парковки', 5000)
ON CONFLICT (fine_id) DO NOTHING;

-- Уведомления
INSERT INTO notifications (notification_id, driver_id, message, is_read, created_at) VALUES
(1, 1, 'Штраф на сумму 4800.00 руб. успешно оплачен', false, '2026-05-29 19:57:24.587314'),
(2, 8, 'Ваш баланс пополнен на 3500.0 руб.', false, '2026-05-29 20:00:27.65248'),
(3, 1, 'Штраф на сумму 1200.00 руб. успешно оплачен', false, '2026-05-29 20:01:04.410168'),
(4, 7, 'Штраф на сумму 750.00 руб. успешно оплачен', false, '2026-05-29 22:03:43.680483'),
(5, 7, 'Ваш баланс пополнен на 10000.0 руб.', false, '2026-05-29 22:03:53.892487'),
(6, 7, 'Ваш баланс пополнен на 10000.0 руб.', false, '2026-05-29 22:04:02.742872')
ON CONFLICT (notification_id) DO NOTHING;

-- =====================================================
-- 6. Сброс последовательностей (обновление автоинкремента)
-- =====================================================

SELECT setval('driver_driver_id_seq', COALESCE((SELECT MAX(driver_id) FROM driver), 1));
SELECT setval('fine_fine_id_seq', COALESCE((SELECT MAX(fine_id) FROM fine), 1));
SELECT setval('parking_parking_id_seq', COALESCE((SELECT MAX(parking_id) FROM parking), 1));
SELECT setval('users_user_id_seq', COALESCE((SELECT MAX(user_id) FROM users), 1));
SELECT setval('inspector_inspector_id_seq', COALESCE((SELECT MAX(inspector_id) FROM inspector), 1));
SELECT setval('notifications_notification_id_seq', COALESCE((SELECT MAX(notification_id) FROM notifications), 1));

-- =====================================================
-- Конец скрипта создания структуры БД
-- =====================================================