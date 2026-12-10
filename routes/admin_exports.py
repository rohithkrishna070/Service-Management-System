import csv
from io import BytesIO, StringIO
from flask import Response, request, send_file
from openpyxl import Workbook
from db import get_db
from utils import admin_required


def _build_export_response(filename_base, headers, rows, fmt):
    if fmt == 'csv':
        si = StringIO()
        writer = csv.writer(si)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
        return Response(
            si.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename_base}.csv'},
        )

    wb = Workbook()
    ws = wb.active
    ws.title = filename_base[:31]
    ws.append(headers)
    for row in rows:
        ws.append([str(v) if v is not None else '' for v in row])

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'{filename_base}.xlsx',
    )


def register_routes(app):
    @app.route('/admin/export/stamping')
    @admin_required
    def export_stamping():
        fmt = request.args.get('format', 'xlsx').lower()
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            """
            SELECT c.name, c.phone, c.address, cs.last_stamp_date, cs.next_due_date, cs.status, cs.contact_status
            FROM customer_stamping cs
            JOIN customers c ON c.id = cs.customer_id
            ORDER BY cs.next_due_date ASC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        headers = ['Customer', 'Phone', 'Address', 'Last Stamp Date', 'Next Due Date', 'Status', 'Contact Status']
        return _build_export_response('stamping_report', headers, rows, fmt)

    @app.route('/admin/export/customers')
    @admin_required
    def export_customers():
        fmt = request.args.get('format', 'xlsx').lower()
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            """
            SELECT id, name, phone, username, address, account_status, customer_status
            FROM customers
            ORDER BY name
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        headers = ['ID', 'Name', 'Phone', 'Username', 'Address', 'Account Status', 'Customer Status']
        return _build_export_response('customers_list', headers, rows, fmt)

    @app.route('/admin/export/requests')
    @admin_required
    def export_requests():
        fmt = request.args.get('format', 'xlsx').lower()
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            """
            SELECT rr.id, c.name, c.phone, rr.machine_type, rr.problem, rr.preferred_date,
                   rr.status, rr.payment_status, rr.service_amount, w.name
            FROM repair_requests rr
            JOIN customers c ON c.id = rr.customer_id
            LEFT JOIN workers w ON w.id = rr.worker_id
            ORDER BY rr.id DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        headers = ['ID', 'Customer', 'Phone', 'Machine', 'Problem', 'Preferred Date', 'Status', 'Payment', 'Amount (INR)', 'Worker']
        return _build_export_response('repair_requests', headers, rows, fmt)
