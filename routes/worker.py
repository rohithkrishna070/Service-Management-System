import os
import uuid
from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
)
from werkzeug.utils import secure_filename
from db import get_db
from utils import allowed_file, worker_required


def register_routes(app):
    @app.route('/worker/dashboard')
    @worker_required
    def worker_dashboard():
        worker_id = request.args.get('worker_id', '').strip()
        status_filter = request.args.get('status', 'All').strip()

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id, name, phone FROM workers ORDER BY name")
        workers = cursor.fetchall()

        sql = """
            SELECT
                rr.id,
                rr.machine_type,
                rr.problem,
                rr.preferred_date,
                rr.status,
                rr.worker_id,
                rr.worker_notes,
                c.name AS customer_name,
                c.phone AS customer_phone,
                c.address AS customer_address,
                w.name AS worker_name,
                m.machine_name,
                m.serial_number
            FROM repair_requests rr
            JOIN customers c ON c.id = rr.customer_id
            LEFT JOIN workers w ON w.id = rr.worker_id
            LEFT JOIN machines m ON m.id = rr.machine_id
            WHERE 1=1
        """
        params = []

        if worker_id:
            sql += " AND rr.worker_id = %s"
            params.append(worker_id)

        if status_filter and status_filter != 'All':
            sql += " AND rr.status = %s"
            params.append(status_filter)

        sql += """
            ORDER BY
                CASE
                    WHEN rr.status = 'Assigned' THEN 1
                    WHEN rr.status = 'In Progress' THEN 2
                    WHEN rr.status = 'Pending' THEN 3
                    WHEN rr.status = 'Completed' THEN 4
                END,
                rr.id DESC
        """

        cursor.execute(sql, params)
        jobs = cursor.fetchall()
        cursor.close()

        return render_template(
            'worker_dashboard.html',
            jobs=jobs,
            workers=workers,
            selected_worker_id=worker_id,
            status_filter=status_filter,
        )

    @app.route('/worker/job/<int:request_id>', methods=['GET', 'POST'])
    @worker_required
    def worker_job_detail(request_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
            new_status = request.form.get('status', 'In Progress')
            worker_notes = request.form.get('worker_notes', '').strip()
            allowed_statuses = ['Assigned', 'In Progress', 'Completed']

            if new_status not in allowed_statuses:
                flash('Invalid status selected.', 'error')
                cursor.close()
                return redirect(f'/worker/job/{request_id}')

            if new_status == 'Completed':
                cursor.execute(
                    """
                    UPDATE repair_requests
                    SET status=%s, worker_notes=%s, completed_at=COALESCE(completed_at, NOW())
                    WHERE id=%s
                    """,
                    (new_status, worker_notes, request_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE repair_requests
                    SET status=%s, worker_notes=%s
                    WHERE id=%s
                    """,
                    (new_status, worker_notes, request_id),
                )

            files = request.files.getlist('documents')
            uploaded = 0
            for file in files:
                if file and file.filename and allowed_file(file.filename):
                    filename = f"{request_id}_{uuid.uuid4().hex}_{secure_filename(file.filename)}"
                    filepath = os.path.join(current_app.config['REPORT_UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    cursor.execute(
                        "INSERT INTO repair_documents (repair_request_id, file_name) VALUES (%s, %s)",
                        (request_id, filename),
                    )
                    uploaded += 1

            db.commit()
            cursor.close()
            msg = 'Job updated successfully.'
            if uploaded:
                msg += f' Uploaded {uploaded} file(s).'
            flash(msg, 'success')
            return redirect(f'/worker/job/{request_id}')

        cursor.execute(
            """
            SELECT
                rr.*,
                c.name AS customer_name,
                c.phone AS customer_phone,
                c.address AS customer_address,
                w.name AS worker_name,
                m.machine_name,
                m.model AS machine_model,
                m.serial_number
            FROM repair_requests rr
            JOIN customers c ON c.id = rr.customer_id
            LEFT JOIN workers w ON w.id = rr.worker_id
            LEFT JOIN machines m ON m.id = rr.machine_id
            WHERE rr.id = %s
            """,
            (request_id,),
        )
        job = cursor.fetchone()

        if not job:
            cursor.close()
            flash('Job not found.', 'error')
            return redirect('/worker/dashboard')

        cursor.execute(
            "SELECT id, file_name, original_name, uploaded_at FROM customer_request_files WHERE repair_request_id=%s ORDER BY uploaded_at DESC",
            (request_id,),
        )
        customer_files = cursor.fetchall()

        cursor.execute(
            "SELECT id, file_name, uploaded_at FROM repair_documents WHERE repair_request_id=%s ORDER BY uploaded_at DESC",
            (request_id,),
        )
        repair_docs = cursor.fetchall()
        cursor.close()

        return render_template(
            'worker_job.html',
            job=job,
            customer_files=customer_files,
            repair_docs=repair_docs,
        )

    @app.route('/worker/customer-file/<int:file_id>')
    @worker_required
    def worker_download_customer_file(file_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT file_name FROM customer_request_files WHERE id=%s", (file_id,))
        file = cursor.fetchone()
        cursor.close()
        if not file:
            return "File not found", 404
        return send_from_directory(
            current_app.config['CUSTOMER_UPLOAD_FOLDER'],
            file['file_name'],
            as_attachment=True,
        )
