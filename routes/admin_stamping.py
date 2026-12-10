from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from flask import flash, redirect, render_template, request, url_for
from db import get_db
from services.reminders import send_due_stamping_reminders
from utils import admin_required


def _calculate_next_due_date(last_stamp_date_str):
    last_date = datetime.strptime(last_stamp_date_str, "%Y-%m-%d")
    return (last_date + relativedelta(years=1)).strftime("%Y-%m-%d")


def register_routes(app):
    @app.route('/admin/stamping')
    @admin_required
    def admin_stamping():
        search = request.args.get('search', '').strip()

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                cs.stamp_id,
                c.id AS customer_id,
                c.name,
                c.phone,
                c.address,
                cs.last_stamp_date,
                cs.next_due_date,
                cs.status,
                cs.contact_status,
                cs.reminder_sent
            FROM customer_stamping cs
            JOIN customers c ON c.id = cs.customer_id
            WHERE c.name LIKE %s OR c.phone LIKE %s OR c.address LIKE %s
            ORDER BY c.name
            """,
            (f"%{search}%", f"%{search}%", f"%{search}%")
        )
        stamping_records = cursor.fetchall()

        today = date.today()
        current_month = today.month
        current_year = today.year

        if current_month == 12:
            next_month = 1
            next_month_year = current_year + 1
        else:
            next_month = current_month + 1
            next_month_year = current_year

        for record in stamping_records:
            if record['status'] in ['Completed', 'Postponed']:
                continue

            due = record['next_due_date']
            if due < today:
                record['status'] = "Overdue"
            elif due.month == current_month and due.year == current_year:
                record['status'] = "Due This Month"
            elif due.month == next_month and due.year == next_month_year:
                record['status'] = "Due Next Month"
            else:
                record['status'] = "Upcoming"

            cursor.execute(
                "UPDATE customer_stamping SET status=%s WHERE stamp_id=%s",
                (record['status'], record['stamp_id'])
            )

        db.commit()
        send_due_stamping_reminders(days_ahead=30)

        cursor.execute("SELECT COUNT(*) AS total FROM customer_stamping WHERE status='Overdue'")
        overdue = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) AS total FROM customer_stamping WHERE status='Due This Month'")
        due_this_month = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) AS total FROM customer_stamping WHERE status='Due Next Month'")
        due_next_month = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) AS total FROM customer_stamping WHERE status='Completed'")
        completed = cursor.fetchone()['total']

        cursor.close()

        return render_template(
            "admin_stamping.html",
            stamping_records=stamping_records,
            overdue=overdue,
            due_this_month=due_this_month,
            due_next_month=due_next_month,
            completed=completed,
            search=search
        )

    @app.route('/admin/stamping/add', methods=['GET', 'POST'])
    @admin_required
    def add_stamping():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            customer_id = request.form['customer_id']
            last_stamp_date = request.form['last_stamp_date']
            remarks = request.form['remarks']
            next_due_str = _calculate_next_due_date(last_stamp_date)

            cursor.execute(
                """
                INSERT INTO customer_stamping
                (customer_id, last_stamp_date, next_due_date, status, remarks)
                VALUES (%s, %s, %s, 'Upcoming', %s)
                """,
                (customer_id, last_stamp_date, next_due_str, remarks)
            )
            db.commit()
            cursor.close()
            return redirect(url_for('admin_stamping'))

        cursor.execute(
            """
            SELECT id, name
            FROM customers
            WHERE id NOT IN (SELECT customer_id FROM customer_stamping)
            ORDER BY name
            """
        )
        customers = cursor.fetchall()
        cursor.close()

        return render_template("add_stamping.html", customers=customers)

    @app.route('/admin/stamping/update/<int:stamp_id>', methods=['GET', 'POST'])
    @admin_required
    def update_stamping(stamp_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            last_stamp_date = request.form['last_stamp_date']
            contact_status = request.form['contact_status']
            remarks = request.form['remarks']
            next_due_str = _calculate_next_due_date(last_stamp_date)

            cursor.execute(
                """
                UPDATE customer_stamping
                SET
                    last_stamp_date=%s,
                    next_due_date=%s,
                    contact_status=%s,
                    remarks=%s,
                    status='Upcoming',
                    reminder_sent=0
                WHERE stamp_id=%s
                """,
                (last_stamp_date, next_due_str, contact_status, remarks, stamp_id)
            )
            db.commit()
            cursor.close()

            flash("Stamping record updated successfully.", "success")
            return redirect(url_for('admin_stamping'))

        cursor.execute(
            """
            SELECT cs.*, c.name
            FROM customer_stamping cs
            JOIN customers c ON c.id=cs.customer_id
            WHERE stamp_id=%s
            """,
            (stamp_id,)
        )
        stamping = cursor.fetchone()
        cursor.close()

        return render_template("update_stamping.html", stamping=stamping)

    @app.route('/send_reminder/<int:customer_id>')
    @admin_required
    def send_reminder(customer_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                cs.stamp_id,
                c.id AS customer_id,
                c.name,
                cs.next_due_date
            FROM customers c
            JOIN customer_stamping cs ON c.id = cs.customer_id
            WHERE c.id = %s
            """,
            (customer_id,)
        )
        customer = cursor.fetchone()

        if not customer:
            cursor.close()
            flash("Customer not found.", "error")
            return redirect('/admin/stamping')

        cursor.execute(
            """
            INSERT INTO notifications (customer_id, title, message)
            VALUES (%s, %s, %s)
            """,
            (
                customer_id,
                "Stamping Reminder",
                f"Your weighing machine stamping is due on {customer['next_due_date']}. Please contact us to book your stamping appointment."
            )
        )

        cursor.execute(
            """
            UPDATE customer_stamping
            SET reminder_sent = 1, contact_status = 'Contacted'
            WHERE customer_id = %s
            """,
            (customer_id,)
        )
        db.commit()
        cursor.close()

        flash("Reminder sent successfully.", "success")
        return redirect('/admin/stamping')
