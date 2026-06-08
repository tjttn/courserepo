# Замените существующий маршрут driver_dashboard на этот

@app.route('/driver')
@login_required
@role_required('driver')
def driver_dashboard():
    if not current_user.driver_id:
        flash('Профиль водителя не найден', 'danger')
        return redirect(url_for('logout'))
    
    conn = get_conn()
    cur = conn.cursor()
    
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


# Обновим маршрут для пополнения баланса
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


# Обновим маршрут для оплаты штрафа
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
