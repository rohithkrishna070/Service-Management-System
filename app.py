import os
from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session

from db import close_db, get_db
from routes import register_all_routes
from services.cache import get_cached
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB upload limit

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['REPORT_UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads', 'repair_reports')
app.config['CUSTOMER_UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads', 'customer_uploads')
app.config['LOGO_UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads', 'logos')
app.config['HERO_UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads', 'hero')
app.config['PRODUCT_UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads', 'products')

for folder in (
    app.config['REPORT_UPLOAD_FOLDER'],
    app.config['CUSTOMER_UPLOAD_FOLDER'],
    app.config['LOGO_UPLOAD_FOLDER'],
    app.config['HERO_UPLOAD_FOLDER'],
    app.config['PRODUCT_UPLOAD_FOLDER'],
):
    os.makedirs(folder, exist_ok=True)


@app.teardown_appcontext
def teardown_db(exception=None):
    close_db(exception)


@app.before_request
def protect_admin_paths():
    """Send unauthenticated visits to administrative URLs to the private login."""
    if request.path.startswith('/admin') and session.get('role') != 'admin':
        return redirect('/weighcare-admin')

@app.after_request
def add_no_cache_headers(response):
    if request.path.startswith('/static/'):
        response.headers["Cache-Control"] = "public, max-age=86400"  # 1 day
        return response

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.context_processor
def notification_count():
    if session.get('role') != 'customer':
        return {'unread_notifications': 0}

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT id FROM customers WHERE username=%s", (session['username'],))
    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        return {'unread_notifications': 0}

    cursor.execute(
        "SELECT COUNT(*) AS total FROM notifications WHERE customer_id=%s AND is_read=0",
        (customer['id'],)
    )
    total = cursor.fetchone()['total']
    cursor.close()

    return {'unread_notifications': total}


@app.context_processor
def inject_website_settings():
    def load_settings():
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM website_settings WHERE id = 1")
        row = cursor.fetchone()
        cursor.close()
        return row

    return {'settings': get_cached('website_settings', 60, load_settings)}

register_all_routes(app)

from services.scheduler import start_scheduler
# Avoid starting twice when Flask debug reloader is active:
if os.getenv("WERKZEUG_RUN_MAIN") == "true" or os.getenv("FLASK_DEBUG", "false").lower() != "true":
    start_scheduler(app)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500


if __name__ == '__main__':
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode)
