import os
import uuid
from flask import (
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
)
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from db import get_db
from utils import admin_required, allowed_file


def register_routes(app):
    @app.route('/admin')
    @admin_required
    def admin():
        return redirect('/admin/dashboard')

    @app.route('/admin/dashboard')
    @admin_required
    def admin_dashboard():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                repair_requests.id,
                customers.name,
                repair_requests.machine_type,
                repair_requests.status
            FROM repair_requests
            JOIN customers ON customers.id = repair_requests.customer_id
            ORDER BY
                CASE
                    WHEN repair_requests.status='Pending' THEN 1
                    WHEN repair_requests.status='Assigned' THEN 2
                    WHEN repair_requests.status='In Progress' THEN 3
                    WHEN repair_requests.status='Completed' THEN 4
                END,
                repair_requests.id DESC
            """
        )
        recent_requests = cursor.fetchall()
        cursor.close()

        c = db.cursor()
        c.execute("SELECT COUNT(*) FROM customers")
        total_customers = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Pending'")
        pending = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Completed'")
        completed = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM workers")
        total_workers = c.fetchone()[0]
        c.close()

        return render_template(
            'admin_dashboard.html',
            total_customers=total_customers,
            pending=pending,
            completed=completed,
            workers=total_workers,
            recent_requests=recent_requests
        )

    @app.route('/admin/requests')
    @admin_required
    def admin_requests():
        search = request.args.get('search', '')

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                repair_requests.id,
                customers.name,
                customers.phone,
                repair_requests.machine_type,
                repair_requests.problem,
                repair_requests.status,
                repair_requests.payment_status,
                repair_requests.service_amount,
                repair_requests.service_amount,
                COUNT(customer_request_files.id) AS total_files
            FROM repair_requests
            JOIN customers ON customers.id = repair_requests.customer_id
            LEFT JOIN customer_request_files
                ON customer_request_files.repair_request_id = repair_requests.id
            WHERE customers.name LIKE %s
            GROUP BY
                repair_requests.id,
                customers.name,
                customers.phone,
                repair_requests.machine_type,
                repair_requests.problem,
                repair_requests.status,
                repair_requests.payment_status,
                repair_requests.service_amount
            ORDER BY
                CASE
                    WHEN repair_requests.status='Pending' THEN 1
                    WHEN repair_requests.status='Assigned' THEN 2
                    WHEN repair_requests.status='In Progress' THEN 3
                    WHEN repair_requests.status='Completed' THEN 4
                END,
                repair_requests.id DESC
            """,
            ('%' + search + '%',)
        )
        requests_list = cursor.fetchall()
        cursor.close()

        return render_template(
            'admin_requests.html',
            requests=requests_list,
            search=search
        )

    @app.route('/update_payment/<int:id>/<payment_status>')
    @admin_required
    def update_payment(id, payment_status):
        allowed = ['Pending', 'Paid']
        if payment_status not in allowed:
            flash("Invalid payment status.", "error")
            return redirect('/admin/requests')

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE repair_requests SET payment_status=%s WHERE id=%s",
            (payment_status, id)
        )
        db.commit()
        cursor.close()

        flash("Payment status updated successfully.", "success")
        return redirect('/admin/requests')

    @app.route('/admin/requests/update_amount/<int:id>', methods=['POST'])
    @admin_required
    def update_service_amount(id):
        raw_amount = request.form.get('service_amount', '0').strip()
        try:
            amount = float(raw_amount)
            if amount < 0:
                raise ValueError
        except ValueError:
            flash("Invalid service amount.", "error")
            return redirect('/admin/requests')

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE repair_requests SET service_amount=%s WHERE id=%s",
            (amount, id),
        )
        db.commit()
        cursor.close()

        flash("Service amount updated.", "success")
        return redirect('/admin/requests')

    @app.route('/assign_worker/<int:id>', methods=['GET', 'POST'])
    @admin_required
    def assign_worker(id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            worker_id = request.form['worker_id']
            cursor.execute(
                """
                UPDATE repair_requests
                SET worker_id=%s, status='Assigned'
                WHERE id=%s
                """,
                (worker_id, id)
            )
            db.commit()
            cursor.close()

            flash('Worker assigned successfully.', 'success')
            return redirect('/admin/requests')

        cursor.execute("SELECT * FROM workers")
        workers = cursor.fetchall()
        cursor.close()

        return render_template('assign_worker.html', workers=workers, request_id=id)

    @app.route('/admin/workers')
    @admin_required
    def admin_workers():
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM workers")
        workers = cursor.fetchall()
        cursor.close()

        return render_template('admin_workers.html', workers=workers)

    @app.route('/admin/add_worker', methods=['GET', 'POST'])
    @admin_required
    def add_worker():
        if request.method == 'POST':
            name = request.form['name']
            phone = request.form['phone']

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "INSERT INTO workers (name, phone) VALUES (%s, %s)",
                (name, phone)
            )
            db.commit()
            cursor.close()

            flash('Worker added successfully.', 'success')
            return redirect('/admin/workers')

        return render_template('add_worker.html')

    @app.route('/admin/delete_worker/<int:worker_id>')
    @admin_required
    def delete_worker(worker_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM workers WHERE id=%s", (worker_id,))
        db.commit()
        cursor.close()

        flash("Worker removed.", "success")
        return redirect('/admin/workers')

    @app.route('/admin/workers/set-login', methods=['POST'])
    @admin_required
    def set_worker_login():
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if not username or not password:
            flash('Username and password are required.', 'error')
            return redirect('/admin/workers')

        hashed = generate_password_hash(password)
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id FROM users WHERE username=%s", (username,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE users SET password=%s, role='worker' WHERE id=%s",
                (hashed, existing['id']),
            )
            flash('Shared worker login password updated.', 'success')
        else:
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, 'worker')",
                (username, hashed),
            )
            flash('Shared worker login created.', 'success')
        db.commit()
        cursor.close()
        return redirect('/admin/workers')

    @app.route('/update_status/<int:id>/<status>')
    @admin_required
    def update_status(id, status):
        allowed = ['Pending', 'Assigned', 'In Progress', 'Completed']
        if status not in allowed:
            flash('Invalid status.', 'error')
            return redirect('/admin/requests')

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE repair_requests SET status=%s WHERE id=%s",
            (status, id)
        )
        db.commit()
        cursor.close()

        flash('Status updated successfully.', 'success')
        return redirect('/admin/requests')

    @app.route('/customer_files/<int:request_id>')
    @admin_required
    def customer_files(request_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, file_name
            FROM customer_request_files
            WHERE repair_request_id=%s
            """,
            (request_id,)
        )
        files = cursor.fetchall()
        cursor.close()

        return render_template("customer_files.html", files=files)

    @app.route('/download_customer_file/<int:file_id>')
    @admin_required
    def download_customer_file(file_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT file_name FROM customer_request_files WHERE id=%s",
            (file_id,)
        )
        file = cursor.fetchone()
        cursor.close()

        if not file:
            return "File not found", 404

        return send_from_directory(
            current_app.config['CUSTOMER_UPLOAD_FOLDER'],
            file['file_name'],
            as_attachment=True
        )

    @app.route('/upload_document/<int:request_id>', methods=['GET', 'POST'])
    @admin_required
    def upload_document(request_id):
        if request.method == 'POST':
            files = request.files.getlist('documents')
            if not files:
                flash('Please select at least one file.', 'error')
                return redirect(request.url)

            db = get_db()
            cursor = db.cursor()
            uploaded = 0

            for file in files:
                if file.filename == '':
                    continue
                if allowed_file(file.filename):
                    filename = f"{request_id}_{uuid.uuid4().hex}_{secure_filename(file.filename)}"
                    filepath = os.path.join(
                        current_app.config['REPORT_UPLOAD_FOLDER'],
                        filename
                    )
                    file.save(filepath)
                    cursor.execute(
                        "INSERT INTO repair_documents (repair_request_id, file_name) VALUES (%s, %s)",
                        (request_id, filename)
                    )
                    uploaded += 1

            db.commit()
            cursor.close()

            flash(f'{uploaded} document(s) uploaded successfully.', 'success')
            return redirect('/admin/requests')

        return render_template('upload_document.html', request_id=request_id)

    @app.route('/delete_document/<int:document_id>')
    @admin_required
    def delete_document(document_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT file_name FROM repair_documents WHERE id=%s",
            (document_id,)
        )
        doc = cursor.fetchone()

        if doc:
            filepath = os.path.join(
                current_app.config['REPORT_UPLOAD_FOLDER'],
                doc['file_name']
            )
            if os.path.exists(filepath):
                os.remove(filepath)

            cursor.execute("DELETE FROM repair_documents WHERE id=%s", (document_id,))
            db.commit()

        cursor.close()
        flash('Document deleted successfully.', 'success')
        return redirect('/admin/requests')

    @app.route('/admin/api/analytics')
    @admin_required
    def admin_analytics_api():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT DATE_FORMAT(preferred_date, '%Y-%m') AS month,
                   COUNT(*) AS total_jobs,
                   COALESCE(SUM(CASE WHEN payment_status='Paid' THEN service_amount ELSE 0 END), 0) AS paid_amount
            FROM repair_requests
            WHERE preferred_date IS NOT NULL
            GROUP BY DATE_FORMAT(preferred_date, '%Y-%m')
            ORDER BY month ASC
            LIMIT 12
            """
        )
        monthly = [
            {
                'month': r['month'],
                'total_jobs': int(r['total_jobs']),
                'paid_amount': float(r['paid_amount'] or 0),
            }
            for r in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT payment_status, COALESCE(SUM(service_amount), 0) AS total FROM repair_requests GROUP BY payment_status"
        )
        revenue = {r['payment_status'] or 'Pending': float(r['total'] or 0) for r in cursor.fetchall()}

        cursor.execute(
            "SELECT status, COUNT(*) AS total FROM customer_stamping GROUP BY status"
        )
        stamping = {r['status'] or 'Upcoming': int(r['total']) for r in cursor.fetchall()}

        cursor.execute(
            """
            SELECT COALESCE(w.name, 'Unassigned') AS worker_name, COUNT(rr.id) AS total
            FROM repair_requests rr
            LEFT JOIN workers w ON w.id = rr.worker_id
            GROUP BY w.id, w.name
            ORDER BY total DESC
            """
        )
        workload = [{'worker': r['worker_name'], 'total': int(r['total'])} for r in cursor.fetchall()]

        cursor.close()
        return jsonify({
            'monthly': monthly,
            'revenue': revenue,
            'stamping': stamping,
            'workload': workload,
        })
