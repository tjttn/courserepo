from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from db import get_conn
from datetime import datetime
from pdf_generator import generate_report_pdf
import io
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User:
    def __init__(self, user_id, username, role, driver_id=None):
        self.id = user_id
        self.username = username
        self.role = role
        self.driver_id = driver_id
        self.is_authenticated = True
        self.is_active = True
        self.is_anonymous = False

    def get_id(self):
        return str(self.id)


@login_manager.user_loader
def load_user(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT user_id, username, role, driver_id FROM users WHERE user_id = %s", (int(user_id),))
    user = cur.fetchone()
    conn.close()
    if user:
        return User(user['user_id'], user['username'], user['role'], user['driver_id'])
    return None


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Пожалуйста, войдите в систему', 'warning')
                return redirect(url_for('login'))
            if current_user.role not in roles:
                flash('У вас нет доступа к этой странице', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)

        return decorated_function

    return decorator


# ==================== АУТЕНТИФИКАЦИЯ ====================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        full_name = request.form['full_name']
        phone_number = request.form['phone_number']
        car_number = request.form['car_number']

        if password != confirm_password:
            flash('Пароли не совпадают', 'danger')
            return redirect(url_for('register'))

        conn = get_conn()
        cur = conn.cursor()

        cur.execute("SELECT user_id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            flash('Пользователь с таким логином уже существует', 'danger')
            conn.close()
            return redirect(url_for('register'))

        try:
            cur.execute("""
                INSERT INTO driver (full_name, phone_number, time_ballance, money_balance)
                VALUES (%s, %s, 300, 0)
                RETURNING driver_id
            """, (full_name, phone_number))
            driver_id = cur.fetchone()['driver_id']

            cur.execute("""
                INSERT INTO auto (car_number, driver_id)
                VALUES (%s, %s)
            """, (car_number, driver_id))

            cur.execute("""
                INSERT INTO users (username, password, role, driver_id)
                VALUES (%s, %s, 'driver', %s)
            """, (username, password, driver_id))

            conn.commit()
            flash('Регистрация успешна! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            conn.rollback()
            flash(f'Ошибка при регистрации: {e}', 'danger')
        finally:
            conn.close()

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT user_id, username, role, driver_id, password FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        conn.close()

        if user and password == user['password']:
            user_obj = User(user['user_id'], user['username'], user['role'], user['driver_id'])
            login_user(user_obj)
            flash(f'Добро пожаловать, {username}!', 'success')

            if user['role'] == 'dispatcher':
                return redirect(url_for('dispatcher_dashboard'))
            elif user['role'] == 'inspector':
                return redirect(url_for('inspector_dashboard'))
            else:
                return redirect(url_for('driver_dashboard'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('login'))


@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'dispatcher':
            return redirect(url_for('dispatcher_dashboard'))
        elif current_user.role == 'inspector':
            return redirect(url_for('inspector_dashboard'))
        else:
            return redirect(url_for('driver_dashboard'))
    return redirect(url_for('login'))


# ==================== ДИСПЕТЧЕР ====================
@app.route('/dispatcher')
@login_required
@role_required('dispatcher')
def dispatcher_dashboard():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM driver")
    drivers_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) FROM fine WHERE fine_status = 'ожидает оплаты'")
    unpaid_fines = cur.fetchone()['count']

    cur.execute("SELECT COALESCE(SUM(time_ballance), 0) as total FROM driver")
    total_balance = cur.fetchone()['total'] or 0

    conn.close()

    return render_template('dispatcher_dashboard.html',
                           drivers_count=drivers_count,
                           unpaid_fines=unpaid_fines,
                           total_balance=float(total_balance))


@app.route('/dispatcher/drivers')
@login_required
@role_required('dispatcher')
def dispatcher_drivers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT d.driver_id, d.full_name, d.phone_number, d.time_ballance, d.money_balance,
               COUNT(f.fine_id) as fines_count,
               SUM(CASE WHEN f.fine_status = 'ожидает оплаты' THEN f.fine_cost::numeric ELSE 0 END) as unpaid_amount
        FROM driver d
        LEFT JOIN fine f ON d.driver_id = f.driver_id
        GROUP BY d.driver_id, d.full_name, d.phone_number, d.time_ballance, d.money_balance
        ORDER BY d.driver_id
    """)
    drivers = cur.fetchall()
    conn.close()
    return render_template('dispatcher_drivers.html', drivers=drivers)


@app.route('/dispatcher/driver_edit/<int:driver_id>', methods=['GET', 'POST'])
@login_required
@role_required('dispatcher')
def dispatcher_driver_edit(driver_id):
    conn = get_conn()
    cur = conn.cursor()

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone_number = request.form.get('phone_number')
        time_ballance = request.form.get('time_ballance')
        money_balance = request.form.get('money_balance')

        cur.execute("""
            UPDATE driver
            SET full_name = %s, phone_number = %s, time_ballance = %s, money_balance = %s
            WHERE driver_id = %s
        """, (full_name, phone_number, time_ballance, money_balance, driver_id))

        conn.commit()
        flash('Данные водителя успешно обновлены', 'success')
        conn.close()
        return redirect(url_for('dispatcher_drivers'))

    cur.execute("""
        SELECT driver_id, full_name, phone_number, time_ballance, money_balance
        FROM driver
        WHERE driver_id = %s
    """, (driver_id,))
    driver = cur.fetchone()
    conn.close()

    if not driver:
        flash('Водитель не найден', 'danger')
        return redirect(url_for('dispatcher_drivers'))

    return render_template('dispatcher_driver_edit.html', driver=driver)


@app.route('/dispatcher/fines')
@login_required
@role_required('dispatcher')
def dispatcher_fines():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT f.fine_id, d.full_name, f.parking_fine_adress, 
               f.fine_status, f.fine_cost, f.why_fine,
               i.inspector_full_name as inspector_name
        FROM fine f
        JOIN driver d ON d.driver_id = f.driver_id
        LEFT JOIN inspector i ON i.inspector_id = f.inspector_id
        ORDER BY f.fine_id DESC
    """)
    fines = cur.fetchall()
    conn.close()
    return render_template('dispatcher_fines.html', fines=fines)


@app.route('/dispatcher/force_pay_fine/<int:fine_id>', methods=['POST'])
@login_required
@role_required('dispatcher')
def dispatcher_force_pay_fine(fine_id):
    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute("CALL pay_fine(%s)", (fine_id,))
        conn.commit()
        flash('Штраф успешно оплачен', 'success')
    except Exception as e:
        flash(f'Ошибка при оплате: {e}', 'danger')
        conn.rollback()
    finally:
        conn.close()

    return redirect(url_for('dispatcher_fines'))


@app.route('/dispatcher/update_fine_status/<int:fine_id>', methods=['POST'])
@login_required
@role_required('dispatcher')
def dispatcher_update_fine_status(fine_id):
    new_status = request.form.get('status')

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        UPDATE fine
        SET fine_status = %s
        WHERE fine_id = %s
    """, (new_status, fine_id))

    conn.commit()
    conn.close()

    flash('Статус штрафа обновлен', 'success')
    return redirect(url_for('dispatcher_fines'))


# ==================== ИНСПЕКТОР ====================
@app.route('/inspector')
@login_required
@role_required('inspector')
def inspector_dashboard():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT f.fine_id, d.full_name, f.parking_fine_adress, 
               f.fine_cost, f.why_fine, f.fine_status
        FROM fine f
        JOIN driver d ON d.driver_id = f.driver_id
        WHERE f.fine_status = 'на рассмотрении'
        ORDER BY f.fine_id
    """)
    pending_fines = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM fine WHERE fine_status = 'на рассмотрении'")
    pending_count = cur.fetchone()['count']

    conn.close()

    return render_template('inspector_dashboard.html',
                           pending_fines=pending_fines,
                           pending_count=pending_count)


@app.route('/inspector/verify_fine/<int:fine_id>', methods=['POST'])
@login_required
@role_required('inspector')
def verify_fine(fine_id):
    action = request.form.get('action')

    conn = get_conn()
    cur = conn.cursor()

    # Получаем inspector_id для текущего пользователя
    cur.execute("SELECT inspector_id FROM users WHERE user_id = %s", (current_user.id,))
    user_data = cur.fetchone()
    inspector_id = user_data['inspector_id'] if user_data and user_data['inspector_id'] else None

    if action == 'confirm':
        if inspector_id:
            cur.execute("""
                UPDATE fine 
                SET fine_status = 'ожидает оплаты', inspector_id = %s
                WHERE fine_id = %s
            """, (inspector_id, fine_id))
        else:
            cur.execute("""
                UPDATE fine 
                SET fine_status = 'ожидает оплаты'
                WHERE fine_id = %s
            """, (fine_id,))
        flash('Штраф подтвержден и ожидает оплаты', 'success')
    else:
        if inspector_id:
            cur.execute("""
                UPDATE fine 
                SET fine_status = 'отклонен', inspector_id = %s
                WHERE fine_id = %s
            """, (inspector_id, fine_id))
        else:
            cur.execute("""
                UPDATE fine 
                SET fine_status = 'отклонен'
                WHERE fine_id = %s
            """, (fine_id,))
        flash('Штраф отклонен', 'warning')

    conn.commit()
    conn.close()

    return redirect(url_for('inspector_dashboard'))


# ==================== ВОДИТЕЛЬ ====================
@app.route('/driver')
@login_required
@role_required('driver')
def driver_dashboard():
    if not current_user.driver_id:
        flash('Профиль водителя не найден', 'danger')
        return redirect(url_for('logout'))

    conn = get_conn()
    cur = conn.cursor()

    # ВАЖНО: добавлено поле money_balance в SELECT
    cur.execute("""
        SELECT full_name, phone_number, time_ballance, money_balance
        FROM driver
        WHERE driver_id = %s
    """, (current_user.driver_id,))
    driver = cur.fetchone()

    cur.execute("""
        SELECT car_number, fine_time
        FROM auto
        WHERE driver_id = %s
    """, (current_user.driver_id,))
    cars = cur.fetchall()

    cur.execute("""
        SELECT fine_id, parking_fine_adress, fine_status, fine_cost, why_fine
        FROM fine
        WHERE driver_id = %s
        ORDER BY fine_id DESC
    """, (current_user.driver_id,))
    fines = cur.fetchall()

    conn.close()

    return render_template('driver_dashboard.html',
                           driver=driver,
                           cars=cars,
                           fines=fines)


@app.route('/driver/add_money', methods=['POST'])
@login_required
@role_required('driver')
def driver_add_money():
    if not current_user.driver_id:
        flash('Профиль водителя не найден', 'danger')
        return redirect(url_for('logout'))

    try:
        amount = float(request.form.get('amount', 0))
        if amount <= 0:
            flash('Сумма должна быть положительной', 'danger')
            return redirect(url_for('driver_dashboard'))

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("CALL add_money_balance(%s, %s)", (current_user.driver_id, amount))
        conn.commit()
        conn.close()

        flash(f'Баланс успешно пополнен на {amount:.2f} руб.', 'success')
    except Exception as e:
        flash(f'Ошибка при пополнении: {e}', 'danger')

    return redirect(url_for('driver_dashboard'))


@app.route('/driver/pay_fine/<int:fine_id>', methods=['POST'])
@login_required
@role_required('driver')
def driver_pay_fine(fine_id):
    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute("CALL pay_fine(%s)", (fine_id,))
        conn.commit()
        flash('Штраф успешно оплачен', 'success')
    except Exception as e:
        flash(f'Ошибка при оплате: {e}', 'danger')
        conn.rollback()
    finally:
        conn.close()

    return redirect(url_for('driver_dashboard'))


# ==================== ОБЩИЕ МАРШРУТЫ ====================
@app.route('/fines')
@login_required
def fines():
    if current_user.role == 'driver' and current_user.driver_id:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT fine_id, parking_fine_adress, fine_status, fine_cost, why_fine
            FROM fine
            WHERE driver_id = %s
            ORDER BY fine_id DESC
        """, (current_user.driver_id,))
        rows = cur.fetchall()
        conn.close()
        return render_template('driver_dashboard.html', fines=rows)

    name = request.args.get("name")
    page = int(request.args.get("page", 1))
    limit = 10
    offset = (page - 1) * limit

    conn = get_conn()
    cur = conn.cursor()

    where = ""
    params = []
    if name:
        where = " WHERE d.full_name ILIKE %s"
        params.append(f"%{name}%")

    cur.execute(f"SELECT COUNT(*) FROM fine f JOIN driver d ON d.driver_id = f.driver_id{where}", params)
    total = cur.fetchone()['count']
    pages = (total + limit - 1) // limit

    cur.execute(f"""
        SELECT f.fine_id, d.full_name, f.parking_fine_adress, f.fine_status, f.fine_cost
        FROM fine f
        JOIN driver d ON d.driver_id = f.driver_id
        {where}
        ORDER BY f.fine_id
        LIMIT %s OFFSET %s
    """, params + [limit, offset])
    rows = cur.fetchall()
    conn.close()

    return render_template("fines.html", rows=rows, page=page, pages=pages, name=name)


@app.route('/report', methods=['GET', 'POST'])
@login_required
def report():
    rows = []

    if request.method == "POST":
        period = request.form.get('period', 'all')

        conn = get_conn()
        cur = conn.cursor()

        if current_user.role == 'driver' and current_user.driver_id:
            cur.execute("""
                SELECT d.full_name, d.time_ballance, a.car_number, a.fine_time
                FROM driver d
                LEFT JOIN auto a ON a.driver_id = d.driver_id
                WHERE d.driver_id = %s
                ORDER BY d.full_name, a.car_number
            """, (current_user.driver_id,))
        else:
            cur.execute("""
                SELECT d.full_name, d.time_ballance, a.car_number, a.fine_time
                FROM driver d
                LEFT JOIN auto a ON a.driver_id = d.driver_id
                ORDER BY d.full_name, a.car_number
            """)

        rows = cur.fetchall()
        conn.close()

        flash(f'Отчёт сформирован за период: {period}', 'success')

    return render_template("report.html", rows=rows)


@app.route('/download_report_pdf', methods=['POST'])
@login_required
def download_report_pdf():
    try:
        period = request.form.get('period', 'all')

        conn = get_conn()
        cur = conn.cursor()

        if current_user.role == 'driver' and current_user.driver_id:
            cur.execute("""
                SELECT d.full_name, d.time_ballance, a.car_number, a.fine_time
                FROM driver d
                LEFT JOIN auto a ON a.driver_id = d.driver_id
                WHERE d.driver_id = %s
                ORDER BY d.full_name, a.car_number
            """, (current_user.driver_id,))
        else:
            cur.execute("""
                SELECT d.full_name, d.time_ballance, a.car_number, a.fine_time
                FROM driver d
                LEFT JOIN auto a ON a.driver_id = d.driver_id
                ORDER BY d.full_name, a.car_number
            """)

        rows = cur.fetchall()
        conn.close()

        # Конвертируем в список словарей
        data = []
        for row in rows:
            data.append({
                'full_name': row['full_name'],
                'time_ballance': row['time_ballance'],
                'car_number': row['car_number'],
                'fine_time': row['fine_time']
            })

        # Генерируем PDF с поддержкой кириллицы
        pdf_buffer = generate_report_pdf(data, period)

        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        flash(f'Ошибка при генерации PDF: {str(e)}', 'danger')
        return redirect(url_for('report'))


if __name__ == '__main__':
    app.run(debug=True)