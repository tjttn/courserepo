-- =====================================================
-- SQL-скрипт триггеров и хранимых процедур
-- Информационная система "Полуавтоматическая парковка"
-- =====================================================

-- Подключение к базе данных (выполнить перед запуском скрипта)
-- \c lab;

-- =====================================================
-- 1. Удаление существующих объектов (для чистой установки)
-- =====================================================

DROP TRIGGER IF EXISTS parking_start_trigger ON parking_process CASCADE;
DROP TRIGGER IF EXISTS parking_end_trigger ON parking_process CASCADE;
DROP FUNCTION IF EXISTS trg_parking_start() CASCADE;
DROP FUNCTION IF EXISTS trg_parking_end() CASCADE;
DROP PROCEDURE IF EXISTS pay_fine(integer) CASCADE;
DROP PROCEDURE IF EXISTS add_money_balance(integer, numeric) CASCADE;
DROP PROCEDURE IF EXISTS add_parking(character varying, integer) CASCADE;
DROP PROCEDURE IF EXISTS delete_parking(integer) CASCADE;

-- =====================================================
-- 2. Функции и триггеры
-- =====================================================

-- 2.1. Триггерная функция для начала парковки (въезд)
CREATE OR REPLACE FUNCTION public.trg_parking_start()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    -- Обновляем статус парковочного места на "занято"
    UPDATE parking_space
    SET parking_space_status = 'occupied'
    WHERE parking_id = NEW.parking_id 
      AND parking_space_number = NEW.parking_space_number;

    -- Уменьшаем количество свободных мест на парковке
    UPDATE parking
    SET "free-places" = "free-places" - 1 
    WHERE parking_id = NEW.parking_id;

    RETURN NEW;
END;
$$;

-- 2.2. Создание триггера для начала парковки
CREATE TRIGGER parking_start_trigger
AFTER INSERT ON public.parking_process
FOR EACH ROW
EXECUTE FUNCTION public.trg_parking_start();

-- 2.3. Триггерная функция для окончания парковки (выезд)
CREATE OR REPLACE FUNCTION public.trg_parking_end()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    -- Проверяем, что время окончания парковки установлено
    IF NEW.end_parking_time2 IS NOT NULL THEN
        -- Освобождаем парковочное место
        UPDATE parking_space
        SET parking_space_status = 'free'
        WHERE parking_id = NEW.parking_id
          AND parking_space_number = NEW.parking_space_number;

        -- Увеличиваем количество свободных мест на парковке
        UPDATE parking
        SET "free-places" = "free-places" + 1 
        WHERE parking_id = NEW.parking_id;
    END IF;

    RETURN NEW;
END;
$$;

-- 2.4. Создание триггера для окончания парковки
CREATE TRIGGER parking_end_trigger
AFTER UPDATE OF end_parking_time2 ON public.parking_process
FOR EACH ROW
EXECUTE FUNCTION public.trg_parking_end();

-- =====================================================
-- 3. Хранимые процедуры
-- =====================================================

-- 3.1. Процедура оплаты штрафа
CREATE OR REPLACE PROCEDURE public.pay_fine(IN p_fine_id integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_driver_id INT;
    v_cost MONEY;
    v_balance NUMERIC;
BEGIN
    -- Получаем данные о штрафе
    SELECT driver_id, fine_cost
    INTO v_driver_id, v_cost
    FROM fine
    WHERE fine_id = p_fine_id
      AND fine_status IN ('ожидает оплаты', 'на рассмотрении');

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Штраф не найден или уже оплачен';
    END IF;

    -- Проверяем денежный баланс
    SELECT money_balance
    INTO v_balance
    FROM driver
    WHERE driver_id = v_driver_id;

    IF v_balance < (v_cost::NUMERIC) THEN
        RAISE EXCEPTION 'Недостаточно денежных средств. Ваш баланс: % руб.', v_balance;
    END IF;

    -- Списываем деньги
    UPDATE driver
    SET money_balance = money_balance - (v_cost::NUMERIC)
    WHERE driver_id = v_driver_id;

    -- Обновляем статус штрафа
    UPDATE fine
    SET fine_status = 'оплачен'
    WHERE fine_id = p_fine_id;

    -- Создаем уведомление для водителя
    INSERT INTO notifications (driver_id, message)
    VALUES (v_driver_id, format('Штраф на сумму %s руб. успешно оплачен', v_cost::NUMERIC));
END;
$$;

-- 3.2. Процедура пополнения денежного баланса
CREATE OR REPLACE PROCEDURE public.add_money_balance(
    IN p_driver_id integer,
    IN p_amount numeric
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Сумма пополнения должна быть положительной';
    END IF;
    
    -- Обновляем денежный баланс
    UPDATE driver
    SET money_balance = money_balance + p_amount
    WHERE driver_id = p_driver_id;
    
    -- Создаем уведомление о пополнении
    INSERT INTO notifications (driver_id, message)
    VALUES (p_driver_id, format('Ваш баланс пополнен на %s руб.', p_amount));
END;
$$;

-- 3.3. Процедура добавления новой парковки
CREATE OR REPLACE PROCEDURE public.add_parking(
    IN p_parking_adress CHARACTER VARYING,
    IN p_total_spaces INTEGER
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_parking_id INTEGER;
    v_space_number INTEGER;
BEGIN
    -- Проверяем, не существует ли уже парковка с таким адресом
    IF EXISTS (SELECT 1 FROM parking WHERE parking_adress = p_parking_adress) THEN
        RAISE EXCEPTION 'Парковка с адресом "%" уже существует', p_parking_adress;
    END IF;
    
    -- Вставляем новую парковку
    INSERT INTO parking (parking_adress, "free-places") 
    VALUES (p_parking_adress, p_total_spaces)
    RETURNING parking_id INTO v_parking_id;
    
    -- Создаем указанное количество парковочных мест
    FOR v_space_number IN 1..p_total_spaces LOOP
        INSERT INTO parking_space (parking_id, parking_space_number, parking_space_status)
        VALUES (v_parking_id, v_space_number, 'free');
    END LOOP;
    
    -- Добавляем адрес в таблицу parking_fine (для возможности штрафов)
    INSERT INTO parking_fine (parking_fine_adress) 
    VALUES (p_parking_adress)
    ON CONFLICT DO NOTHING;
    
    RAISE NOTICE 'Добавлена парковка "%" с % местами', p_parking_adress, p_total_spaces;
END;
$$;

-- 3.4. Процедура удаления парковки
CREATE OR REPLACE PROCEDURE public.delete_parking(IN p_parking_id integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_parking_adress VARCHAR(256);
BEGIN
    -- Получаем адрес парковки для уведомления
    SELECT parking_adress INTO v_parking_adress 
    FROM parking WHERE parking_id = p_parking_id;
    
    -- Удаляем связанные записи (каскадно через внешние ключи)
    -- Сначала удаляем процессы парковки
    DELETE FROM parking_process WHERE parking_id = p_parking_id;
    
    -- Удаляем парковочные места
    DELETE FROM parking_space WHERE parking_id = p_parking_id;
    
    -- Удаляем записи из barrier
    DELETE FROM barrier WHERE parking_id = p_parking_id;
    
    -- Удаляем саму парковку
    DELETE FROM parking WHERE parking_id = p_parking_id;
    
    -- Создаем уведомление об удалении
    INSERT INTO notifications (driver_id, message) 
    VALUES (NULL, format('Удалена парковка: %s (ID: %)', v_parking_adress, p_parking_id));
    
    RAISE NOTICE 'Парковка % успешно удалена', v_parking_adress;
END;
$$;

-- =====================================================
-- 4. Проверка работоспособности (опционально)
-- =====================================================

-- Пример вызова процедур (закомментированы)
-- CALL pay_fine(104);
-- CALL add_money_balance(1, 1000);
-- CALL add_parking('г. Липецк, ул. Ленина, 10', 50);
-- CALL delete_parking(10);

-- =====================================================
-- Конец скрипта триггеров и хранимых процедур
-- =====================================================