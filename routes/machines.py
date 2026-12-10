from datetime import datetime
from dateutil.relativedelta import relativedelta
from flask import flash, redirect, render_template, request, session, url_for
from db import get_db
from services.reminders import compute_stamping_status
from utils import admin_required, customer_required

PER_PAGE = 25


def _parse_dates(last_stamp_str, next_due_str):
    last_dt = datetime.strptime(last_stamp_str, "%Y-%m-%d").date() if last_stamp_str else None
    if next_due_str:
        due_dt = datetime.strptime(next_due_str, "%Y-%m-%d").date()
    elif last_dt:
        due_dt = last_dt + relativedelta(years=1)
    else:
        due_dt = None
    return last_dt, due_dt


def _query_machines(cursor, customer_id, search, status_filter, page):
    where_clauses = ["customer_id = %s"]
    params = [customer_id]

    if search:
        where_clauses.append("(machine_name LIKE %s OR model LIKE %s OR serial_number LIKE %s)")
        like = f"%{search}%"
        params.extend([like, like, like])

    if status_filter and status_filter != 'All':
        where_clauses.append("status = %s")
        params.append(status_filter)

    where_sql = " AND ".join(where_clauses)

    cursor.execute(f"SELECT COUNT(*) AS total FROM machines WHERE {where_sql}", params)
    total = cursor.fetchone()['total']

    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = max(1, min(page, total_pages))
    offset = (page - 1) * PER_PAGE

    cursor.execute(
        f"""
        SELECT *
        FROM machines
        WHERE {where_sql}
        ORDER BY next_stamping_due IS NULL, next_stamping_due ASC, id DESC
        LIMIT %s OFFSET %s
        """,
        params + [PER_PAGE, offset],
    )
    machines = cursor.fetchall()

    for m in machines:
        m['status'] = compute_stamping_status(m['next_stamping_due'], m['status'])

    return machines, total, page, total_pages


def register_routes(app):
    @app.route('/admin/customer/<int:customer_id>/machines')
    @admin_required
    def admin_customer_machines(customer_id):
        search = request.args.get('search', '').strip()
        status_filter = request.args.get('status', 'All').strip()
        page = request.args.get('page', 1, type=int)

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id, name, phone FROM customers WHERE id=%s", (customer_id,))
        customer = cursor.fetchone()
        if not customer:
            cursor.close()
            flash("Customer not found.", "error")
            return redirect(url_for('admin_customers'))

        machines, total, page, total_pages = _query_machines(
            cursor, customer_id, search, status_filter, page
        )
        cursor.close()

        return render_template(
            'admin_customer_machines.html',
            customer=customer,
            machines=machines,
            total=total,
            page=page,
            total_pages=total_pages,
            search=search,
            status_filter=status_filter,
        )

    @app.route('/admin/customer/<int:customer_id>/machines/add', methods=['POST'])
    @admin_required
    def add_customer_machine(customer_id):
        machine_name = request.form.get('machine_name', '').strip()
        model = request.form.get('model', '').strip() or None
        serial_number = request.form.get('serial_number', '').strip() or None
        capacity = request.form.get('capacity', '').strip() or None
        last_stamp_str = request.form.get('last_stamping_date', '').strip()
        next_due_str = request.form.get('next_stamping_due', '').strip()
        remarks = request.form.get('remarks', '').strip() or None

        if not machine_name:
            flash("Machine name is required.", "error")
            return redirect(url_for('admin_customer_machines', customer_id=customer_id))

        last_dt, due_dt = _parse_dates(last_stamp_str, next_due_str)
        status = compute_stamping_status(due_dt)

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            """
            INSERT INTO machines
            (customer_id, machine_name, model, serial_number, capacity, last_stamping_date, next_stamping_due, status, remarks)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (customer_id, machine_name, model, serial_number, capacity, last_dt, due_dt, status, remarks),
        )
        db.commit()
        cursor.close()

        flash("Machine added successfully.", "success")
        return redirect(url_for('admin_customer_machines', customer_id=customer_id))

    @app.route('/admin/machines/<int:machine_id>/edit', methods=['POST'])
    @admin_required
    def edit_machine(machine_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT customer_id FROM machines WHERE id=%s", (machine_id,))
        machine = cursor.fetchone()
        if not machine:
            cursor.close()
            flash("Machine not found.", "error")
            return redirect(url_for('admin_customers'))

        customer_id = machine['customer_id']
        machine_name = request.form.get('machine_name', '').strip()
        model = request.form.get('model', '').strip() or None
        serial_number = request.form.get('serial_number', '').strip() or None
        capacity = request.form.get('capacity', '').strip() or None
        last_stamp_str = request.form.get('last_stamping_date', '').strip()
        next_due_str = request.form.get('next_stamping_due', '').strip()
        status_override = request.form.get('status', '').strip()
        remarks = request.form.get('remarks', '').strip() or None

        last_dt, due_dt = _parse_dates(last_stamp_str, next_due_str)
        status = status_override if status_override in ('Completed', 'Postponed') else compute_stamping_status(due_dt)

        cursor.execute(
            """
            UPDATE machines
            SET machine_name=%s, model=%s, serial_number=%s, capacity=%s,
                last_stamping_date=%s, next_stamping_due=%s, status=%s, remarks=%s
            WHERE id=%s
            """,
            (machine_name, model, serial_number, capacity, last_dt, due_dt, status, remarks, machine_id),
        )
        db.commit()
        cursor.close()

        flash("Machine updated.", "success")
        return redirect(url_for('admin_customer_machines', customer_id=customer_id))

    @app.route('/admin/machines/<int:machine_id>/delete', methods=['POST'])
    @admin_required
    def delete_machine(machine_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT customer_id FROM machines WHERE id=%s", (machine_id,))
        machine = cursor.fetchone()
        if not machine:
            cursor.close()
            flash("Machine not found.", "error")
            return redirect(url_for('admin_customers'))

        customer_id = machine['customer_id']
        cursor.execute("DELETE FROM machines WHERE id=%s", (machine_id,))
        db.commit()
        cursor.close()

        flash("Machine removed.", "success")
        return redirect(url_for('admin_customer_machines', customer_id=customer_id))

    @app.route('/my_machines')
    @customer_required
    def my_machines():
        search = request.args.get('search', '').strip()
        status_filter = request.args.get('status', 'All').strip()
        page = request.args.get('page', 1, type=int)

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id, name FROM customers WHERE username=%s", (session['username'],))
        customer = cursor.fetchone()
        if not customer:
            cursor.close()
            return redirect('/request')

        machines, total, page, total_pages = _query_machines(
            cursor, customer['id'], search, status_filter, page
        )
        cursor.close()

        return render_template(
            'my_machines.html',
            customer=customer,
            machines=machines,
            total=total,
            page=page,
            total_pages=total_pages,
            search=search,
            status_filter=status_filter,
        )
