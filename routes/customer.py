import os
import uuid
from datetime import date
from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
)
from werkzeug.utils import secure_filename
from db import get_db
from services.pdf_invoice import build_invoice_pdf
from utils import allowed_file, customer_required


def register_routes(app):
    @app.route('/request', methods=['GET', 'POST'])
    @customer_required
    def request_page():
        if request.method == 'POST':
            name = request.form['name']
            phone = request.form['phone']
            address = request.form['address']
            machine_type = request.form['machine_type']
            machine_id = request.form.get('machine_id') or None
            problem = request.form['problem']
            preferred_date = request.form['preferred_date']

            db = get_db()
            cursor = db.cursor(buffered=True)

            cursor.execute(
                "SELECT id FROM customers WHERE username=%s LIMIT 1",
                (session['username'],)
            )
            customer = cursor.fetchone()

            if customer:
                customer_id = customer[0]
            else:
                cursor.execute(
                    """
                    INSERT INTO customers (name, phone, address, username)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (name, phone, address, session['username'])
                )
                db.commit()
                customer_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO repair_requests
                (customer_id, machine_id, machine_type, problem, status, payment_status, preferred_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (customer_id, machine_id, machine_type, problem, "Pending", "Pending", preferred_date)
            )
            db.commit()
            repair_request_id = cursor.lastrowid

            files = request.files.getlist("customer_files")
            for file in files:
                if file.filename == "":
                    continue
                if allowed_file(file.filename):
                    original_name = secure_filename(file.filename)
                    stored_name = f"{repair_request_id}_{uuid.uuid4().hex}_{original_name}"
                    filepath = os.path.join(
                        current_app.config['CUSTOMER_UPLOAD_FOLDER'],
                        stored_name
                    )
                    file.save(filepath)
                    cursor.execute(
                        """
                        INSERT INTO customer_request_files
                        (repair_request_id, file_name, original_name)
                        VALUES (%s, %s, %s)
                        """,
                        (repair_request_id, stored_name, original_name)
                    )

            db.commit()
            cursor.close()

            flash("Your service request was submitted successfully!", "success")
            return redirect('/my_requests')

        return render_template("request.html")

    @app.route('/my_requests')
    @customer_required
    def my_requests():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                rr.id,
                rr.machine_type,
                rr.problem,
                rr.status,
                rr.preferred_date,
                rr.payment_status,
                COUNT(cf.id) AS total_files
            FROM repair_requests rr
            JOIN customers c ON rr.customer_id = c.id
            LEFT JOIN customer_request_files cf ON cf.repair_request_id = rr.id
            WHERE c.username = %s
            GROUP BY rr.id, rr.machine_type, rr.problem, rr.status, rr.preferred_date, rr.payment_status
            ORDER BY rr.id DESC
            """,
            (session['username'],)
        )
        requests = cursor.fetchall()
        cursor.close()

        return render_template('my_requests.html', requests=requests)

    @app.route('/notifications')
    @customer_required
    def notifications():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM customers WHERE username=%s", (session['username'],))
        customer = cursor.fetchone()

        if not customer:
            cursor.close()
            return redirect('/request')

        cursor.execute(
            """
            SELECT *
            FROM notifications
            WHERE customer_id=%s
            ORDER BY created_at DESC
            """,
            (customer['id'],)
        )
        notifications_list = cursor.fetchall()
        cursor.close()

        return render_template("notifications.html", notifications=notifications_list)

    @app.route('/notification/read/<int:notification_id>')
    @customer_required
    def mark_notification_read(notification_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM customers WHERE username=%s", (session['username'],))
        customer = cursor.fetchone()

        if customer:
            cursor.execute(
                """
                UPDATE notifications
                SET is_read=1
                WHERE notification_id=%s AND customer_id=%s
                """,
                (notification_id, customer['id'])
            )
            db.commit()

        cursor.close()
        flash("Notification marked as read.", "success")
        return redirect('/notifications')

    @app.route('/my_uploaded_files/<int:request_id>')
    @customer_required
    def my_uploaded_files(request_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT rr.id
            FROM repair_requests rr
            JOIN customers c ON rr.customer_id = c.id
            WHERE rr.id = %s AND c.username = %s
            """,
            (request_id, session['username'])
        )

        if not cursor.fetchone():
            cursor.close()
            return "Access Denied", 403

        cursor.execute(
            """
            SELECT id, file_name, original_name, uploaded_at
            FROM customer_request_files
            WHERE repair_request_id = %s
            ORDER BY uploaded_at DESC
            """,
            (request_id,)
        )
        files = cursor.fetchall()
        cursor.close()

        return render_template("customer_uploaded_files.html", files=files)

    @app.route('/download_my_file/<int:file_id>')
    @customer_required
    def download_my_file(file_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT customer_request_files.file_name, customers.username
            FROM customer_request_files
            JOIN repair_requests ON repair_requests.id = customer_request_files.repair_request_id
            JOIN customers ON customers.id = repair_requests.customer_id
            WHERE customer_request_files.id = %s
            """,
            (file_id,)
        )
        file = cursor.fetchone()
        cursor.close()

        if not file:
            return "File not found", 404

        if file['username'] != session['username']:
            return "Access Denied", 403

        return send_from_directory(
            current_app.config['CUSTOMER_UPLOAD_FOLDER'],
            file['file_name'],
            as_attachment=True
        )

    @app.route('/documents/<int:request_id>')
    def documents(request_id):
        if 'role' not in session:
            return redirect('/login')

        db = get_db()
        cursor = db.cursor(dictionary=True)

        if session['role'] == 'customer':
            cursor.execute(
                """
                SELECT rr.id
                FROM repair_requests rr
                JOIN customers c ON rr.customer_id = c.id
                WHERE rr.id = %s AND c.username = %s
                """,
                (request_id, session['username'])
            )
            if not cursor.fetchone():
                cursor.close()
                return "Access Denied", 403

        cursor.execute(
            """
            SELECT id, file_name, uploaded_at
            FROM repair_documents
            WHERE repair_request_id = %s
            ORDER BY uploaded_at DESC
            """,
            (request_id,)
        )
        docs = cursor.fetchall()
        cursor.close()

        return render_template("documents.html", documents=docs, request_id=request_id)

    @app.route('/download_document/<int:document_id>')
    def download_document(document_id):
        if 'role' not in session:
            return redirect('/login')

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT rd.file_name, c.username
            FROM repair_documents rd
            JOIN repair_requests rr ON rr.id = rd.repair_request_id
            JOIN customers c ON c.id = rr.customer_id
            WHERE rd.id = %s
            """,
            (document_id,)
        )
        doc = cursor.fetchone()
        cursor.close()

        if not doc:
            return "Document not found", 404

        if session['role'] not in ('admin', 'worker') and doc['username'] != session.get('username'):
            return "Access Denied", 403

        return send_from_directory(
            current_app.config['REPORT_UPLOAD_FOLDER'],
            doc['file_name'],
            as_attachment=True
        )

    @app.route('/my_stamping')
    @customer_required
    def my_stamping():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                c.name,
                cs.last_stamp_date,
                cs.next_due_date,
                cs.status,
                cs.contact_status,
                cs.remarks
            FROM customer_stamping cs
            JOIN customers c ON cs.customer_id = c.id
            WHERE c.username=%s
            """,
            (session['username'],)
        )
        stamping = cursor.fetchone()
        cursor.close()

        if stamping:
            today = date.today()
            current_month = today.month
            current_year = today.year

            if current_month == 12:
                next_month = 1
                next_month_year = current_year + 1
            else:
                next_month = current_month + 1
                next_month_year = current_year

            due = stamping['next_due_date']
            if stamping['status'] not in ['Completed', 'Postponed']:
                if due < today:
                    stamping['status'] = "🔴 Overdue"
                elif due.month == current_month and due.year == current_year:
                    stamping['status'] = "🟠 Due This Month"
                elif due.month == next_month and due.year == next_month_year:
                    stamping['status'] = "🟡 Due Next Month"
                else:
                    stamping['status'] = "🟢 Upcoming"

        return render_template("my_stamping.html", stamping=stamping)

    @app.route('/invoice/<int:request_id>/pdf')
    def download_invoice_pdf(request_id):
        if 'role' not in session:
            return redirect('/login')

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                rr.*,
                c.name AS customer_name,
                c.phone AS customer_phone,
                c.address AS customer_address,
                c.username AS customer_username,
                m.machine_name,
                m.serial_number
            FROM repair_requests rr
            JOIN customers c ON c.id = rr.customer_id
            LEFT JOIN machines m ON m.id = rr.machine_id
            WHERE rr.id = %s
            """,
            (request_id,),
        )
        req_data = cursor.fetchone()

        if not req_data:
            cursor.close()
            return "Request not found", 404

        if session.get('role') != 'admin' and req_data['customer_username'] != session.get('username'):
            cursor.close()
            return "Access Denied", 403

        if not req_data.get('invoice_number'):
            inv_no = f"INV-{req_data['id']:05d}"
            cursor.execute(
                "UPDATE repair_requests SET invoice_number=%s WHERE id=%s",
                (inv_no, request_id),
            )
            db.commit()
            req_data['invoice_number'] = inv_no

        cursor.execute("SELECT * FROM website_settings WHERE id=1")
        settings = cursor.fetchone()
        cursor.close()

        pdf_buffer = build_invoice_pdf(req_data, settings)
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"{req_data['invoice_number']}.pdf",
        )
