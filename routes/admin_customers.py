from datetime import date, datetime
from flask import flash, redirect, render_template, request, url_for
from db import get_db
from utils import admin_required


def _get_event_date(item):
    value = item["event_date"]
    if value is None:
        return date.min
    if isinstance(value, datetime):
        return value.date()
    return value


def register_routes(app):
    @app.route('/admin/customers')
    @admin_required
    def admin_customers():
        search = request.args.get('search', '').strip()
        status = request.args.get('status', 'All')

        db = get_db()
        cursor = db.cursor(dictionary=True)

        sql = """
            SELECT
                id,
                name,
                phone,
                username,
                account_status,
                customer_status
            FROM customers
            WHERE (name LIKE %s OR username LIKE %s OR phone LIKE %s)
        """
        params = [f'%{search}%', f'%{search}%', f'%{search}%']

        if status != "All":
            sql += " AND customer_status=%s"
            params.append(status)

        sql += " ORDER BY name"

        cursor.execute(sql, params)
        customers = cursor.fetchall()
        cursor.close()

        return render_template(
            "admin_customers.html",
            customers=customers,
            search=search,
            status=status
        )

    @app.route('/admin/customers/add', methods=['GET', 'POST'])
    @admin_required
    def add_customer():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            name = request.form['name']
            phone = request.form['phone']
            address = request.form['address']
            username = request.form['username']

            cursor.execute("SELECT id FROM customers WHERE username=%s", (username,))
            if cursor.fetchone():
                flash("Username already exists.", "error")
                cursor.close()
                return redirect(url_for('add_customer'))

            cursor.execute("SELECT id FROM customers WHERE phone=%s", (phone,))
            if cursor.fetchone():
                flash("Phone number already exists.", "error")
                cursor.close()
                return redirect(url_for('add_customer'))

            cursor.execute(
                """
                INSERT INTO customers (name, phone, address, username, account_status)
                VALUES (%s, %s, %s, %s, 'Not Activated')
                """,
                (name, phone, address, username)
            )
            db.commit()
            cursor.close()

            flash("Customer added successfully.", "success")
            return redirect(url_for('admin_customers'))

        cursor.close()
        return render_template("add_customer.html")

    @app.route('/admin/customers/edit/<int:customer_id>', methods=['GET', 'POST'])
    @admin_required
    def edit_customer(customer_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            name = request.form['name']
            phone = request.form['phone']
            address = request.form['address']
            username = request.form['username']

            cursor.execute(
                "SELECT id FROM customers WHERE username=%s AND id!=%s",
                (username, customer_id)
            )
            if cursor.fetchone():
                flash("Username already exists.", "error")
                cursor.close()
                return redirect(url_for('edit_customer', customer_id=customer_id))

            cursor.execute(
                "SELECT id FROM customers WHERE phone=%s AND id!=%s",
                (phone, customer_id)
            )
            if cursor.fetchone():
                flash("Phone number already exists.", "error")
                cursor.close()
                return redirect(url_for('edit_customer', customer_id=customer_id))

            cursor.execute(
                """
                UPDATE customers
                SET name=%s, phone=%s, address=%s, username=%s
                WHERE id=%s
                """,
                (name, phone, address, username, customer_id)
            )
            db.commit()
            cursor.close()

            flash("Customer updated successfully.", "success")
            return redirect(url_for('admin_customers'))

        cursor.execute("SELECT * FROM customers WHERE id=%s", (customer_id,))
        customer = cursor.fetchone()
        cursor.close()

        return render_template("edit_customer.html", customer=customer)

    @app.route('/admin/customers/delete/<int:customer_id>')
    @admin_required
    def delete_customer(customer_id):
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute(
                "UPDATE customers SET customer_status = 'Inactive' WHERE id = %s",
                (customer_id,)
            )
            db.commit()
            flash("Customer deactivated successfully.", "success")
        except Exception as e:
            db.rollback()
            print("Error deactivating customer:", e)
            flash("Could not deactivate customer.", "error")
        finally:
            cursor.close()

        return redirect(url_for('admin_customers'))

    @app.route('/admin/customers/deactivate/<int:customer_id>')
    @admin_required
    def deactivate_customer(customer_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE customers SET customer_status='Inactive' WHERE id=%s",
            (customer_id,)
        )
        db.commit()
        cursor.close()

        flash("Customer deactivated successfully.", "success")
        return redirect(url_for('admin_customers'))

    @app.route('/admin/customers/activate/<int:customer_id>')
    @admin_required
    def activate_customer_admin(customer_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE customers SET customer_status='Active' WHERE id=%s",
            (customer_id,)
        )
        db.commit()
        cursor.close()

        flash("Customer activated successfully.", "success")
        return redirect(url_for('admin_customers'))

    @app.route('/admin/customer/<int:customer_id>')
    @admin_required
    def customer_details(customer_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM customers WHERE id=%s", (customer_id,))
        customer = cursor.fetchone()

        if not customer:
            cursor.close()
            flash("Customer not found.", "error")
            return redirect(url_for('admin_customers'))

        cursor.execute(
            """
            SELECT id, machine_type, problem, status, preferred_date, payment_status
            FROM repair_requests
            WHERE customer_id=%s
            ORDER BY id DESC
            """,
            (customer_id,)
        )
        repairs = cursor.fetchall()

        cursor.execute(
            "SELECT * FROM customer_stamping WHERE customer_id=%s",
            (customer_id,)
        )
        stamping = cursor.fetchone()

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_repairs,
                SUM(status='Completed') AS completed,
                SUM(status='Pending') AS pending,
                SUM(status IN ('Assigned', 'In Progress')) AS assigned
            FROM repair_requests
            WHERE customer_id=%s
            """,
            (customer_id,)
        )
        stats = cursor.fetchone()

        total_repairs = stats['total_repairs'] or 0
        completed = stats['completed'] or 0
        pending = stats['pending'] or 0
        assigned = stats['assigned'] or 0

        cursor.execute(
            """
            SELECT
                customer_request_files.id,
                customer_request_files.original_name,
                customer_request_files.uploaded_at,
                repair_requests.id AS request_id
            FROM customer_request_files
            JOIN repair_requests ON repair_requests.id = customer_request_files.repair_request_id
            WHERE repair_requests.customer_id=%s
            ORDER BY customer_request_files.uploaded_at DESC
            """,
            (customer_id,)
        )
        customer_files = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                repair_documents.id,
                repair_documents.file_name,
                repair_documents.uploaded_at,
                repair_requests.id AS request_id,
                repair_requests.machine_type
            FROM repair_documents
            JOIN repair_requests ON repair_requests.id = repair_documents.repair_request_id
            WHERE repair_requests.customer_id=%s
            ORDER BY repair_documents.uploaded_at DESC
            """,
            (customer_id,)
        )
        repair_reports = cursor.fetchall()

        timeline = []
        cursor.execute(
            """
            SELECT preferred_date AS event_date, CONCAT('Repair Request - ', machine_type) AS event
            FROM repair_requests
            WHERE customer_id=%s
            """,
            (customer_id,)
        )
        timeline.extend(cursor.fetchall())

        cursor.execute(
            """
            SELECT last_stamp_date AS event_date, 'Annual Stamping Completed' AS event
            FROM customer_stamping
            WHERE customer_id=%s
            """,
            (customer_id,)
        )
        timeline.extend(cursor.fetchall())

        cursor.execute(
            """
            SELECT uploaded_at AS event_date, 'Repair Report Uploaded' AS event
            FROM repair_documents rd
            JOIN repair_requests rr ON rd.repair_request_id = rr.id
            WHERE rr.customer_id=%s
            """,
            (customer_id,)
        )
        timeline.extend(cursor.fetchall())

        timeline.sort(key=_get_event_date, reverse=True)
        cursor.close()

        return render_template(
            "customer_details.html",
            customer=customer,
            repairs=repairs,
            stamping=stamping,
            total_repairs=total_repairs,
            completed=completed,
            pending=pending,
            assigned=assigned,
            customer_files=customer_files,
            repair_reports=repair_reports,
            timeline=timeline
        )
