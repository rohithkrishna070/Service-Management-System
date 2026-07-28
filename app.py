from PIL.Image import item
from flask import Flask, render_template, request, redirect, session, flash , url_for
from flask import send_from_directory
from matplotlib.pylab import record
from scipy import stats
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from datetime import date, datetime
from dotenv import load_dotenv
import uuid
import os
load_dotenv()

app = Flask(__name__)

ALLOWED_EXTENSIONS = {
    'pdf',
    'doc',
    'docx',
    'jpg',
    'jpeg',
    'png'
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    'uploads',
    'repair_reports'
)

CUSTOMER_UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    'uploads',
    'customer_uploads'
)

app.config['REPORT_UPLOAD_FOLDER'] = REPORT_UPLOAD_FOLDER
app.config['CUSTOMER_UPLOAD_FOLDER'] = CUSTOMER_UPLOAD_FOLDER

app.config['LOGO_UPLOAD_FOLDER'] = os.path.join(
    app.root_path,
    'static',
    'uploads',
    'logos'
)

app.config['HERO_UPLOAD_FOLDER'] = os.path.join(
    app.root_path,
    'static',
    'uploads',
    'hero'
)

PRODUCT_UPLOAD_FOLDER = os.path.join(
    app.root_path,
    'static',
    'uploads',
    'products'
)

app.config['PRODUCT_UPLOAD_FOLDER'] = PRODUCT_UPLOAD_FOLDER

os.makedirs(
    app.config['PRODUCT_UPLOAD_FOLDER'],
    exist_ok=True
)

os.makedirs(REPORT_UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CUSTOMER_UPLOAD_FOLDER, exist_ok=True)
os.makedirs(app.config['LOGO_UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['HERO_UPLOAD_FOLDER'], exist_ok=True)

app.secret_key = os.getenv("SECRET_KEY")


@app.before_request
def protect_admin_paths():
    """Send unauthenticated visits to administrative URLs to the private login."""
    if (
        request.path.startswith('/admin')
        and session.get('role') != 'admin'
    ):
        return redirect('/weighcare-admin')

@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        passwd=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )
@app.route('/')
def home():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # -----------------------------
    # WEBSITE SETTINGS
    # -----------------------------

    cursor.execute("""
        SELECT *
        FROM website_settings
        WHERE id=1
    """)

    settings = cursor.fetchone()


    # -----------------------------
    # SERVICES
    # -----------------------------

    cursor.execute("""
        SELECT *
        FROM services
        ORDER BY created_at DESC
    """)

    services = cursor.fetchall()


    cursor.close()
    db.close()


    return render_template(
        'index.html',
        settings=settings,
        services=services
    )


@app.route('/about')
def about():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM website_settings
        WHERE id=1
    """)

    settings = cursor.fetchone()


    cursor.execute("""
        SELECT *
        FROM services
        ORDER BY created_at DESC
    """)

    services = cursor.fetchall()


    cursor.close()
    db.close()


    return render_template(
        'about.html',
        settings=settings,
        services=services
    )

@app.route('/products')
def products():

    db = get_db()
    cursor = db.cursor(dictionary=True)


    cursor.execute("""
        SELECT *
        FROM products
        ORDER BY created_at DESC
    """)


    products = cursor.fetchall()


    cursor.close()
    db.close()


    return render_template(
        'products.html',
        products=products
    )

@app.route('/pricing')
def pricing():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM pricing
        ORDER BY created_at DESC
    """)

    pricing_items = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'pricing.html',
        pricing_items=pricing_items
    )

@app.route('/admin/pricing')
def admin_pricing():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM pricing
        ORDER BY created_at DESC
    """)

    pricing = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'admin_pricing.html',
        pricing=pricing
    )

@app.route('/admin/pricing/add', methods=['GET', 'POST'])
def add_pricing():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    if request.method == 'POST':

        title = request.form.get(
            'title',
            ''
        ).strip()

        description = request.form.get(
            'description',
            ''
        ).strip()

        price = request.form.get(
            'price'
        )

        # Title is the only required field

        if not title:

            flash(
                'Pricing title is required.',
                'error'
            )

            return redirect(
                url_for('add_pricing')
            )

        db = get_db()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO pricing
            (
                title,
                description,
                price
            )
            VALUES
            (%s, %s, %s)
        """, (
            title,
            description or None,
            price or None
        ))

        db.commit()

        cursor.close()
        db.close()

        flash(
            'Pricing item added successfully.',
            'success'
        )

        return redirect(
            url_for('admin_pricing')
        )

    return render_template(
        'add_pricing.html'
    )

@app.route(
    '/admin/pricing/edit/<int:pricing_id>',
    methods=['GET', 'POST']
)
def edit_pricing(pricing_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM pricing
        WHERE id=%s
    """, (pricing_id,))

    pricing_item = cursor.fetchone()

    if not pricing_item:

        cursor.close()
        db.close()

        flash(
            'Pricing item not found.',
            'error'
        )

        return redirect(
            url_for('admin_pricing')
        )


    if request.method == 'POST':

        title = request.form.get(
            'title',
            ''
        ).strip()

        description = request.form.get(
            'description',
            ''
        ).strip()

        price = request.form.get(
            'price'
        )


        if not title:

            flash(
                'Pricing title is required.',
                'error'
            )

            cursor.close()
            db.close()

            return redirect(
                url_for(
                    'edit_pricing',
                    pricing_id=pricing_id
                )
            )


        cursor.execute("""
            UPDATE pricing
            SET
                title=%s,
                description=%s,
                price=%s
            WHERE id=%s
        """, (
            title,
            description or None,
            price or None,
            pricing_id
        ))


        db.commit()

        cursor.close()
        db.close()

        flash(
            'Pricing item updated successfully.',
            'success'
        )

        return redirect(
            url_for('admin_pricing')
        )


    cursor.close()
    db.close()

    return render_template(
        'edit_pricing.html',
        pricing_item=pricing_item
    )

@app.route(
    '/admin/pricing/delete/<int:pricing_id>'
)
def delete_pricing(pricing_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM pricing
        WHERE id=%s
    """, (pricing_id,))

    db.commit()

    cursor.close()
    db.close()

    flash(
        'Pricing item deleted successfully.',
        'success'
    )

    return redirect(
        url_for('admin_pricing')
    )


@app.route('/contact')
def contact():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM website_settings
        WHERE id=1
    """)

    settings = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        'contact.html',
        settings=settings
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            "SELECT password , role FROM users WHERE username=%s",
            (username,)
        )

        user = cursor.fetchone()
        db.close()

        if user and check_password_hash(user[0], password) and user[1] == 'customer':
            session['username'] = username
            session['role'] = 'customer'
            return redirect('/request')

        flash('Invalid username or password.', 'error')

    return render_template('login.html')

@app.route('/weighcare-admin', methods=['GET', 'POST'])
def login2():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            "SELECT password , role FROM users WHERE username=%s",
            (username,)
        )

        user = cursor.fetchone()
        db.close()
        if user and check_password_hash(user[0], password) and user[1] == 'admin':
            session['username'] = username
            session['role'] = 'admin'
            return redirect('/admin/dashboard')

        flash('Invalid admin credentials.', 'error')

    return render_template('login2.html')


@app.route('/login2')
def legacy_admin_login():
    """Keep old bookmarked URLs from exposing the admin login publicly."""
    return redirect('/weighcare-admin')

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor(dictionary=True)

        # Check if customer exists
        cursor.execute("""
            SELECT id, account_status
            FROM customers
            WHERE username=%s
        """, (username,))

        customer = cursor.fetchone()

        if not customer:

            flash(
                "Username not found. Please contact the office.",
                "error"
            )

            cursor.close()
            db.close()

            return render_template("register.html")

        if customer['account_status'] == 'Activated':

            flash(
                "Account already activated. Please login.",
                "error"
            )

            cursor.close()
            db.close()

            return redirect(url_for("login"))

        hashed_password = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users
            (
                username,
                password,
                role
            )
            VALUES
            (%s,%s,'customer')
        """,
        (
            username,
            hashed_password
        ))

        cursor.execute("""
            UPDATE customers
            SET account_status='Activated'
            WHERE username=%s
        """, (username,))

        db.commit()

        cursor.close()
        db.close()

        flash(
            "Account activated successfully. Please login.",
            "success"
        )

        return redirect(url_for("login"))

    return render_template("register.html")

@app.route('/activate_account', methods=['GET', 'POST'])
def activate_account():

    if request.method == 'POST':

        username = request.form['username']
        phone = request.form['phone']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # ----------------------------
        # Check Password Match
        # ----------------------------
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for('activate_account'))

        db = get_db()
        cursor = db.cursor(dictionary=True)

        # ----------------------------
        # Verify Customer
        # ----------------------------
        cursor.execute("""
            SELECT *
            FROM customers
            WHERE username=%s
            AND phone=%s
        """, (username, phone))

        customer = cursor.fetchone()

        if not customer:

            cursor.close()
            db.close()

            flash(
                "Invalid username or phone number.",
                "error"
            )

            return redirect(url_for('activate_account'))

        # ----------------------------
        # Check if Login Already Exists
        # ----------------------------
        cursor.execute("""
            SELECT id
            FROM users
            WHERE username=%s
        """, (username,))

        existing_user = cursor.fetchone()

        # ----------------------------
        # If already exists
        # ----------------------------
        if existing_user:

            cursor.execute("""
                UPDATE customers
                SET account_status='Activated'
                WHERE username=%s
            """, (username,))

            db.commit()

            cursor.close()
            db.close()

            flash(
                "Account already exists. Please login.",
                "success"
            )

            return redirect(url_for('login'))

        # ----------------------------
        # Create Login Account
        # ----------------------------
        hashed_password = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users
            (
                username,
                password,
                role
            )
            VALUES
            (%s,%s,'customer')
        """,
        (
            username,
            hashed_password
        ))

        # ----------------------------
        # Activate Customer
        # ----------------------------
        cursor.execute("""
            UPDATE customers
            SET account_status='Activated'
            WHERE username=%s
        """, (username,))

        db.commit()

        cursor.close()
        db.close()

        flash(
            "Account activated successfully. Please login.",
            "success"
        )

        return redirect(url_for('login'))

    return render_template("activate_account.html")

@app.route('/request', methods=['GET', 'POST'])
def request_page():

    if 'role' not in session:
        return redirect('/login')

    if session['role'] != 'customer':
        return redirect('/login')

    if request.method == 'POST':

        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        machine_type = request.form['machine_type']
        problem = request.form['problem']
        preferred_date = request.form['preferred_date']

        db = get_db()
        cursor = db.cursor(buffered=True)

        # -----------------------------------
        # Check if customer already exists
        # -----------------------------------

        cursor.execute(
            """
            SELECT id
            FROM customers
            WHERE username=%s
            LIMIT 1
            """,
            (session['username'],)
        )

        customer = cursor.fetchone()

        if customer:
            customer_id = customer[0]

        else:

            cursor.execute("""
                INSERT INTO customers
                (
                    name,
                    phone,
                    address,
                    username
                )
                VALUES
                (%s,%s,%s,%s)
            """,
            (
                name,
                phone,
                address,
                session['username']
            ))

            db.commit()
            customer_id = cursor.lastrowid

        # -----------------------------------
        # Insert Repair Request
        # -----------------------------------

        cursor.execute("""
            INSERT INTO repair_requests
            (
                customer_id,
                machine_type,
                problem,
                status,
                payment_status,
                preferred_date
            )
            VALUES
            (%s,%s,%s,%s,%s,%s)
        """,
        (
            customer_id,
            machine_type,
            problem,
            "Pending",          # Repair Status
            "Pending",          # Payment Status
            preferred_date
        ))

        db.commit()

        repair_request_id = cursor.lastrowid

        # -----------------------------------
        # Save Uploaded Files
        # -----------------------------------

        files = request.files.getlist("customer_files")

        for file in files:

            if file.filename == "":
                continue

            if allowed_file(file.filename):

                original_name = secure_filename(file.filename)

                stored_name = (
                    f"{repair_request_id}_"
                    f"{uuid.uuid4().hex}_"
                    f"{original_name}"
                )

                filepath = os.path.join(
                    app.config['CUSTOMER_UPLOAD_FOLDER'],
                    stored_name
                )

                file.save(filepath)

                cursor.execute("""
                    INSERT INTO customer_request_files
                    (
                        repair_request_id,
                        file_name,
                        original_name
                    )
                    VALUES
                    (%s,%s,%s)
                """,
                (
                    repair_request_id,
                    stored_name,
                    original_name
                ))

        db.commit()

        cursor.close()
        db.close()

        flash(
            "Your service request was submitted successfully!",
            "success"
        )

        return redirect('/my_requests')

    return render_template("request.html")

@app.route('/admin')
def admin():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    return redirect('/admin/dashboard')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            repair_requests.id,
            customers.name,
            repair_requests.machine_type,
            repair_requests.status
        FROM repair_requests
        JOIN customers
        ON customers.id = repair_requests.customer_id
        ORDER BY
            CASE
                WHEN repair_requests.status='Pending' THEN 1
                WHEN repair_requests.status='Assigned' THEN 2
                WHEN repair_requests.status='In Progress' THEN 3
                WHEN repair_requests.status='Completed' THEN 4
            END,
            repair_requests.id DESC
    """)

    recent_requests = cursor.fetchall()

    c = db.cursor()

    c.execute("SELECT COUNT(*) FROM customers")
    total_customers = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Pending'")
    pending = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Completed'")
    completed = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM workers")
    total_workers = c.fetchone()[0]

    db.close()

    return render_template(
        'admin_dashboard.html',
        total_customers=total_customers,
        pending=pending,
        completed=completed,
        workers=total_workers,
        recent_requests=recent_requests
    )

@app.route('/admin/requests')
def admin_requests():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    search = request.args.get('search', '')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
SELECT
    repair_requests.id,
    customers.name,
    customers.phone,
    repair_requests.machine_type,
    repair_requests.problem,
    repair_requests.status,
    repair_requests.payment_status,
    COUNT(customer_request_files.id) AS total_files

FROM repair_requests

JOIN customers
ON customers.id = repair_requests.customer_id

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
repair_requests.payment_status

ORDER BY
CASE
    WHEN repair_requests.status='Pending' THEN 1
    WHEN repair_requests.status='Assigned' THEN 2
    WHEN repair_requests.status='In Progress' THEN 3
    WHEN repair_requests.status='Completed' THEN 4
END,
repair_requests.id DESC
""", ('%' + search + '%',))

    requests = cursor.fetchall()
    db.close()

    return render_template(
        'admin_requests.html',
        requests=requests,
        search=search
    )

@app.route('/update_payment/<int:id>/<payment_status>')
def update_payment(id, payment_status):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    allowed = ['Pending', 'Paid']

    if payment_status not in allowed:
        flash("Invalid payment status.", "error")
        return redirect('/admin/requests')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE repair_requests
        SET payment_status=%s
        WHERE id=%s
    """, (payment_status, id))

    db.commit()

    cursor.close()
    db.close()

    flash("Payment status updated successfully.", "success")

    return redirect('/admin/requests')


@app.route('/assign_worker/<int:id>', methods=['GET', 'POST'])
def assign_worker(id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':
        worker_id = request.form['worker_id']

        cursor.execute(
            """
            UPDATE repair_requests
            SET worker_id=%s,
                status='Assigned'
            WHERE id=%s
            """,
            (worker_id, id)
        )

        db.commit()
        db.close()

        flash('Worker assigned successfully.', 'success')
        return redirect('/admin/requests')

    cursor.execute("SELECT * FROM workers")
    workers = cursor.fetchall()
    
    db.close()

    return render_template(
        'assign_worker.html',
        workers=workers,
        request_id=id
    )

@app.route('/admin/workers')
def admin_workers():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM workers")
    workers = cursor.fetchall()
    db.close()

    return render_template('admin_workers.html', workers=workers)


@app.route('/admin/add_worker', methods=['GET', 'POST'])
def add_worker():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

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
        db.close()

        flash('Worker added successfully.', 'success')
        return redirect('/admin/workers')

    return render_template('add_worker.html')

@app.route('/admin/delete_worker/<int:worker_id>')
def delete_worker(worker_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM workers WHERE id=%s",
        (worker_id,)
    )

    db.commit()
    db.close()

    flash("Worker removed.", "success")

    return redirect('/admin/workers')

@app.route('/update_status/<int:id>/<status>')
def update_status(id, status):
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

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
    db.close()

    flash('Status updated successfully.', 'success')
    return redirect('/admin/requests')

@app.route('/my_requests')
def my_requests():
    if 'role' not in session  or session ['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Get only requests for logged-in user
    cursor.execute("""
SELECT
    rr.id,
    rr.machine_type,
    rr.problem,
    rr.status,
    rr.preferred_date,
    rr.payment_status,
    COUNT(cf.id) AS total_files

FROM repair_requests rr

JOIN customers c
ON rr.customer_id=c.id

LEFT JOIN customer_request_files cf 
ON cf.repair_request_id=rr.id

WHERE c.username=%s

GROUP BY
rr.id,
rr.machine_type,
rr.problem,
rr.status,
rr.preferred_date

ORDER BY rr.id DESC
""", (session['username'],))

    requests = cursor.fetchall()
    db.close()

    return render_template('my_requests.html', requests=requests)
@app.route('/notifications')
def notifications():

    if 'role' not in session or session['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT id
        FROM customers
        WHERE username=%s
    """, (session['username'],))

    customer = cursor.fetchone()

    if not customer:
        db.close()
        return redirect('/request')

    cursor.execute("""
        SELECT *
        FROM notifications
        WHERE customer_id=%s
        ORDER BY created_at DESC
    """, (customer['id'],))

    notifications = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "notifications.html",
        notifications=notifications
    )
@app.route('/notification/read/<int:notification_id>')
def mark_notification_read(notification_id):

    if 'role' not in session or session['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE notifications
        SET is_read=1
        WHERE notification_id=%s
    """, (notification_id,))

    db.commit()

    cursor.close()
    db.close()

    flash("Notification marked as read.", "success")

    return redirect('/notifications')

@app.context_processor
def notification_count():

    if 'role' not in session or session['role'] != 'customer':
        return dict(unread_notifications=0)

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT id
        FROM customers
        WHERE username=%s
    """, (session['username'],))

    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        db.close()
        return dict(unread_notifications=0)

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM notifications
        WHERE customer_id=%s
        AND is_read=0
    """, (customer['id'],))

    total = cursor.fetchone()['total']

    cursor.close()
    db.close()

    return dict(
        unread_notifications=total
    )

@app.route('/customer_files/<int:request_id>')
def customer_files(request_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')

    db = get_db()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            id,
            file_name
        FROM customer_request_files
        WHERE repair_request_id=%s
    """, (request_id,))

    files = cursor.fetchall()

    db.close()

    return render_template(
        "customer_files.html",
        files=files
    )

@app.route('/download_customer_file/<int:file_id>')
def download_customer_file(file_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')

    db = get_db()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT file_name
        FROM customer_request_files
        WHERE id=%s
    """, (file_id,))

    file = cursor.fetchone()

    db.close()

    if not file:
        return "File not found"

    return send_from_directory(
        app.config['CUSTOMER_UPLOAD_FOLDER'],
        file['file_name'],
        as_attachment=True
    )

@app.route('/my_uploaded_files/<int:request_id>')
def my_uploaded_files(request_id):

    if 'role' not in session or session['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Verify that this request belongs to the logged-in customer
    cursor.execute("""
        SELECT rr.id
        FROM repair_requests rr
        JOIN customers c
        ON rr.customer_id = c.id
        WHERE rr.id = %s
        AND c.username = %s
    """, (request_id, session['username']))

    if not cursor.fetchone():
        db.close()
        return "Access Denied"

    cursor.execute("""
        SELECT
            id,
            file_name,
            original_name,
            uploaded_at
        FROM customer_request_files
        WHERE repair_request_id = %s
        ORDER BY uploaded_at DESC
    """, (request_id,))

    files = cursor.fetchall()

    db.close()

    return render_template(
        "customer_uploaded_files.html",
        files=files
    )

@app.route('/download_my_file/<int:file_id>')
def download_my_file(file_id):

    if 'role' not in session or session['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            customer_request_files.file_name,
            customers.username
        FROM customer_request_files
        JOIN repair_requests
        ON repair_requests.id = customer_request_files.repair_request_id
        JOIN customers
        ON customers.id = repair_requests.customer_id
        WHERE customer_request_files.id = %s
    """, (file_id,))

    file = cursor.fetchone()

    db.close()

    if not file:
        return "File not found"

    if file['username'] != session['username']:
        return "Access Denied"

    return send_from_directory(
        app.config['CUSTOMER_UPLOAD_FOLDER'],
        file['file_name'],
        as_attachment=True
    )


@app.route('/upload_document/<int:request_id>', methods=['GET', 'POST'])
def upload_document(request_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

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

                filename = (
                     f"{request_id}_"
                     f"{uuid.uuid4().hex}_"
                     f"{secure_filename(file.filename)}"
                      )
                filepath = os.path.join(
                   app.config['REPORT_UPLOAD_FOLDER'],
                    filename
                )

                file.save(filepath)

                cursor.execute("""
                    INSERT INTO repair_documents
                    (repair_request_id, file_name)
                    VALUES (%s, %s)
                """,
                (
                    request_id,
                    filename
                ))

                uploaded += 1

        db.commit()
        db.close()

        flash(f'{uploaded} document(s) uploaded successfully.', 'success')

        return redirect('/admin/requests')

    return render_template(
        'upload_document.html',
        request_id=request_id
    )
@app.route('/download_document/<int:document_id>')
def download_document(document_id):

    if 'role' not in session:
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT file_name
        FROM repair_documents
        WHERE id=%s
    """, (document_id,))

    doc = cursor.fetchone()

    db.close()

    if not doc:
        return "Document not found"

    return send_from_directory(
        app.config['REPORT_UPLOAD_FOLDER'],
        doc['file_name'],
        as_attachment=True
    )
@app.route('/delete_document/<int:document_id>')
def delete_document(document_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT file_name
        FROM repair_documents
        WHERE id=%s
    """, (document_id,))

    doc = cursor.fetchone()

    if doc:

        filepath = os.path.join(
            app.config['REPORT_UPLOAD_FOLDER'],
            doc['file_name']
        )

        if os.path.exists(filepath):
            os.remove(filepath)

        cursor.execute("""
            DELETE FROM repair_documents
            WHERE id=%s
        """, (document_id,))

        db.commit()

    db.close()

    flash('Document deleted successfully.', 'success')

    return redirect('/admin/requests')

@app.route('/documents/<int:request_id>')
def documents(request_id):

    if 'role' not in session:
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # If customer, verify ownership
    if session['role'] == 'customer':

        cursor.execute("""
            SELECT rr.id
            FROM repair_requests rr
            JOIN customers c
            ON rr.customer_id = c.id
            WHERE rr.id = %s
            AND c.username = %s
        """, (request_id, session['username']))

        if not cursor.fetchone():
            cursor.close()
            db.close()
            return "Access Denied"

    cursor.execute("""
        SELECT
            id,
            file_name,
            uploaded_at
        FROM repair_documents
        WHERE repair_request_id = %s
        ORDER BY uploaded_at DESC
    """, (request_id,))

    documents = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "documents.html",
        documents=documents,
        request_id=request_id
    )

from datetime import date

from datetime import date

@app.route('/admin/stamping')
def admin_stamping():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    search = request.args.get('search', '')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            cs.stamp_id,
            c.id as customer_id,
            c.name,
            c.phone,
            c.address,
            cs.last_stamp_date,
            cs.next_due_date,
            cs.status,
            cs.contact_status,
            cs.reminder_sent
        FROM customer_stamping cs
        JOIN customers c
            ON c.id = cs.customer_id
        WHERE c.name LIKE %s
        ORDER BY c.name
    """, ('%' + search + '%',))

    stamping_records = cursor.fetchall()

    # ------------------------------------
    # Dynamic Status Calculation
    # ------------------------------------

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

        # Don't change completed/postponed records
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

        # Save updated status to database
        cursor.execute("""
            UPDATE customer_stamping
            SET status=%s
            WHERE stamp_id=%s
        """, (
            record['status'],
            record['stamp_id']
        ))

    db.commit()

    # ------------------------------------
    # Dashboard Summary
    # ------------------------------------

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM customer_stamping
        WHERE status='Overdue'
    """)
    overdue = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM customer_stamping
        WHERE status='Due This Month'
    """)
    due_this_month = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM customer_stamping
        WHERE status='Due Next Month'
    """)
    due_next_month = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM customer_stamping
        WHERE status='Completed'
    """)
    completed = cursor.fetchone()['total']

    cursor.close()
    db.close()

    return render_template(
        "admin_stamping.html",
        stamping_records=stamping_records,
        overdue=overdue,
        due_this_month=due_this_month,
        due_next_month=due_next_month,
        completed=completed
    )

@app.route('/admin/stamping/add', methods=['GET', 'POST'])
def add_stamping():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':

        customer_id = request.form['customer_id']
        last_stamp_date = request.form['last_stamp_date']
        remarks = request.form['remarks']

        from datetime import datetime
        from dateutil.relativedelta import relativedelta

        last_date = datetime.strptime(last_stamp_date, "%Y-%m-%d")

        next_due = last_date + relativedelta(years=1)

        cursor.execute("""
            INSERT INTO customer_stamping
            (
                customer_id,
                last_stamp_date,
                next_due_date,
                status,
                remarks
            )
            VALUES
            (%s,%s,%s,'Upcoming',%s)
        """,
        (
            customer_id,
            last_stamp_date,
            next_due.strftime("%Y-%m-%d"),
            remarks
        ))

        db.commit()

        cursor.close()
        db.close()

        return redirect(url_for('admin_stamping'))

    cursor.execute("""
        SELECT
            id,
            name
        FROM customers
        WHERE id NOT IN
        (
            SELECT customer_id
            FROM customer_stamping
        )
        ORDER BY name
    """)

    customers = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "add_stamping.html",
        customers=customers
    )

@app.route('/admin/stamping/update/<int:stamp_id>', methods=['GET', 'POST'])
def update_stamping(stamp_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':

        last_stamp_date = request.form['last_stamp_date']
        contact_status = request.form['contact_status']
        remarks = request.form['remarks']

        from datetime import datetime
        from dateutil.relativedelta import relativedelta

        last_date = datetime.strptime(
            last_stamp_date,
            "%Y-%m-%d"
        )

        next_due = last_date + relativedelta(years=1)

        cursor.execute("""
            UPDATE customer_stamping
            SET
                last_stamp_date=%s,
                next_due_date=%s,
                contact_status=%s,
                remarks=%s,
                status='Upcoming'
            WHERE stamp_id=%s
        """,
        (
            last_stamp_date,
            next_due.strftime("%Y-%m-%d"),
            contact_status,
            remarks,
            stamp_id
        ))

        db.commit()

        cursor.close()
        db.close()

        flash("Stamping record updated successfully.", "success")

        return redirect(url_for('admin_stamping'))

    cursor.execute("""
        SELECT
            cs.*,
            c.name
        FROM customer_stamping cs
        JOIN customers c
        ON c.id=cs.customer_id
        WHERE stamp_id=%s
    """, (stamp_id,))

    stamping = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "update_stamping.html",
        stamping=stamping
    )

from datetime import date

@app.route('/my_stamping')
def my_stamping():

    if 'role' not in session or session['role'] != 'customer':
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            c.name,
            cs.last_stamp_date,
            cs.next_due_date,
            cs.status,
            cs.contact_status,
            cs.remarks
        FROM customer_stamping cs
        JOIN customers c
        ON cs.customer_id = c.id
        WHERE c.username=%s
    """, (session['username'],))

    stamping = cursor.fetchone()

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

    cursor.close()
    db.close()

    return render_template(
        "my_stamping.html",
        stamping=stamping
    )

@app.route('/send_reminder/<int:customer_id>')
def send_reminder(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Get customer information
    cursor.execute("""
        SELECT
            cs.stamp_id,
            c.id as customer_id,
            c.name,
            cs.next_due_date
        FROM customers c
        JOIN customer_stamping cs
        ON c.id = cs.customer_id
        WHERE c.id = %s
    """, (customer_id,))

    customer = cursor.fetchone()

    if not customer:
        db.close()
        flash("Customer not found.", "error")
        return redirect('/admin/stamping')

    # Create website notification
    cursor.execute("""
        INSERT INTO notifications
        (customer_id, title, message)
        VALUES (%s, %s, %s)
    """, (
        customer_id,
        "Stamping Reminder",
        f"Your weighing machine stamping is due on {customer['next_due_date']}. Please contact us to book your stamping appointment."
    ))

    # Update contact status
    cursor.execute("""
        UPDATE customer_stamping
        SET
            reminder_sent = 1,
            contact_status = 'Contacted'
        WHERE customer_id = %s
    """, (customer_id,))

    db.commit()
    db.close()

    flash("Reminder sent successfully.", "success")

    return redirect('/admin/stamping')

@app.route('/admin/customers')
def admin_customers():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    search = request.args.get('search', '')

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
    WHERE
        (
            name LIKE %s
            OR username LIKE %s
            OR phone LIKE %s
        )
    """

    params = [
        '%' + search + '%',
        '%' + search + '%',
        '%' + search + '%'
    ]

    if status != "All":

        sql += " AND customer_status=%s"

        params.append(status)

    sql += " ORDER BY name"

    cursor.execute(sql, params)

    customers = cursor.fetchall()

    cursor.close()

    db.close()

    return render_template(
        "admin_customers.html",
        customers=customers,
        search=search,
        status=status
    )
@app.route('/admin/customers/add', methods=['GET', 'POST'])
def add_customer():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':

        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        username = request.form['username']

        # Check username
        cursor.execute("""
            SELECT id
            FROM customers
            WHERE username=%s
        """, (username,))

        if cursor.fetchone():

            flash("Username already exists.", "error")

            cursor.close()
            db.close()

            return redirect(url_for('add_customer'))

        # Check phone
        cursor.execute("""
            SELECT id
            FROM customers
            WHERE phone=%s
        """, (phone,))

        if cursor.fetchone():

            flash("Phone number already exists.", "error")

            cursor.close()
            db.close()

            return redirect(url_for('add_customer'))

        cursor.execute("""
            INSERT INTO customers
            (
                name,
                phone,
                address,
                username,
                account_status
            )
            VALUES
            (%s,%s,%s,%s,'Not Activated')
        """,
        (
            name,
            phone,
            address,
            username
        ))

        db.commit()

        cursor.close()
        db.close()

        flash("Customer added successfully.", "success")

        return redirect(url_for('admin_customers'))

    # GET request
    cursor.close()
    db.close()

    return render_template("add_customer.html")
    

@app.route('/admin/customers/edit/<int:customer_id>', methods=['GET', 'POST'])
def edit_customer(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':

        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        username = request.form['username']

        # -----------------------------
        # Check duplicate username
        # -----------------------------
        cursor.execute("""
            SELECT id
            FROM customers
            WHERE username=%s
            AND id!=%s
        """, (username, customer_id))

        if cursor.fetchone():

            flash("Username already exists.", "error")

            cursor.close()
            db.close()

            return redirect(
                url_for(
                    'edit_customer',
                    customer_id=customer_id
                )
            )

        # -----------------------------
        # Check duplicate phone
        # -----------------------------
        cursor.execute("""
            SELECT id
            FROM customers
            WHERE phone=%s
            AND id!=%s
        """, (phone, customer_id))

        if cursor.fetchone():

            flash("Phone number already exists.", "error")

            cursor.close()
            db.close()

            return redirect(
                url_for(
                    'edit_customer',
                    customer_id=customer_id
                )
            )

        # -----------------------------
        # Update Customer
        # -----------------------------
        cursor.execute("""
            UPDATE customers
            SET
                name=%s,
                phone=%s,
                address=%s,
                username=%s
            WHERE id=%s
        """,
        (
            name,
            phone,
            address,
            username,
            customer_id
        ))

        db.commit()

        cursor.close()
        db.close()

        flash(
            "Customer updated successfully.",
            "success"
        )

        return redirect(url_for('admin_customers'))

    # -----------------------------
    # Load Customer
    # -----------------------------

    cursor.execute("""
        SELECT *
        FROM customers
        WHERE id=%s
    """, (customer_id,))

    customer = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        "edit_customer.html",
        customer=customer
    )

@app.route('/admin/customers/delete/<int:customer_id>')
def delete_customer(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    try:

        cursor.execute("""
            UPDATE customers
            SET customer_status = 'Inactive'
            WHERE id = %s
        """, (customer_id,))

        db.commit()

        flash(
            "Customer deactivated successfully.",
            "success"
        )

    except Exception as e:

        db.rollback()

        print("Error deactivating customer:", e)

        flash(
            "Could not deactivate customer.",
            "error"
        )

    finally:

        cursor.close()
        db.close()

    return redirect(url_for('admin_customers'))

@app.route('/admin/customers/deactivate/<int:customer_id>')
def deactivate_customer(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE customers
        SET customer_status='Inactive'
        WHERE id=%s
    """, (customer_id,))

    db.commit()

    cursor.close()
    db.close()

    flash("Customer deactivated successfully.", "success")

    return redirect(url_for('admin_customers'))

@app.route('/admin/customers/activate/<int:customer_id>')
def activate_customer_admin(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE customers
        SET customer_status='Active'
        WHERE id=%s
    """, (customer_id,))

    db.commit()

    cursor.close()
    db.close()

    flash("Customer activated successfully.", "success")

    return redirect(url_for('admin_customers'))
 
@app.route('/admin/customer/<int:customer_id>')
def customer_details(customer_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # ----------------------------------
    # Customer Information
    # ----------------------------------

    cursor.execute("""
        SELECT *
        FROM customers
        WHERE id=%s
    """, (customer_id,))

    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        db.close()

        flash("Customer not found.", "error")
        return redirect(url_for('admin_customers'))

    # ----------------------------------
    # Repair Requests
    # ----------------------------------

    cursor.execute("""
        SELECT
            id,
            machine_type,
            problem,
            status,
            preferred_date,
            payment_status
        FROM repair_requests
        WHERE customer_id=%s
        ORDER BY id DESC
    """, (customer_id,))

    repairs = cursor.fetchall()

    # ----------------------------------
    # Annual Stamping
    # ----------------------------------

    cursor.execute("""
        SELECT *
        FROM customer_stamping
        WHERE customer_id=%s
    """, (customer_id,))

    stamping = cursor.fetchone()

    # ----------------------------------
    # Statistics
    # ----------------------------------

    cursor.execute("""
    SELECT
        COUNT(*) AS total_repairs,
        SUM(status='Completed') AS completed,
        SUM(status='Pending') AS pending,
        SUM(status IN ('Assigned','In Progress')) AS assigned
    FROM repair_requests
    WHERE customer_id=%s
""", (customer_id,))

    stats = cursor.fetchone()

    total_repairs = stats['total_repairs'] or 0
    completed = stats['completed'] or 0
    pending = stats['pending'] or 0
    assigned = stats['assigned'] or 0
    # ----------------------------------
    # Customer Uploaded Files
    # ----------------------------------

    cursor.execute("""
        SELECT
            customer_request_files.id,
            customer_request_files.original_name,
            customer_request_files.uploaded_at,
            repair_requests.id AS request_id
        FROM customer_request_files

        JOIN repair_requests
        ON repair_requests.id =
           customer_request_files.repair_request_id

        WHERE repair_requests.customer_id=%s

        ORDER BY customer_request_files.uploaded_at DESC
    """, (customer_id,))

    customer_files = cursor.fetchall()

    # ----------------------------------
    # Admin Uploaded Repair Reports
    # ----------------------------------

    cursor.execute("""
        SELECT
            repair_documents.id,
            repair_documents.file_name,
            repair_documents.uploaded_at,
            repair_requests.id AS request_id,
            repair_requests.machine_type
        FROM repair_documents

        JOIN repair_requests
        ON repair_requests.id = repair_documents.repair_request_id

        WHERE repair_requests.customer_id=%s

        ORDER BY repair_documents.uploaded_at DESC
    """, (customer_id,))

    repair_reports = cursor.fetchall()

    # ----------------------------------
    # Customer Timeline
    # ----------------------------------

    timeline = []

    # Repair Requests

    cursor.execute("""
        SELECT
            preferred_date AS event_date,
            CONCAT('Repair Request - ', machine_type) AS event
        FROM repair_requests
        WHERE customer_id=%s
    """, (customer_id,))

    timeline.extend(cursor.fetchall())

    # Annual Stamping

    cursor.execute("""
        SELECT
            last_stamp_date AS event_date,
            'Annual Stamping Completed' AS event
        FROM customer_stamping
        WHERE customer_id=%s
    """, (customer_id,))

    timeline.extend(cursor.fetchall())

    # Repair Reports Uploaded

    cursor.execute("""
        SELECT
            uploaded_at AS event_date,
            'Repair Report Uploaded' AS event
        FROM repair_documents rd
        JOIN repair_requests rr
        ON rd.repair_request_id = rr.id
        WHERE rr.customer_id=%s
    """, (customer_id,))

    timeline.extend(cursor.fetchall())

        # ----------------------------------
    # Sort Timeline
    # ----------------------------------

    from datetime import datetime, date

    def get_event_date(item):
        value = item["event_date"]

        if value is None:
            return date.min

        if isinstance(value, datetime):
            return value.date()

        return value

    timeline.sort(
        key=get_event_date,
        reverse=True
    )
    cursor.close()
    db.close()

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
@app.route('/admin/website-settings', methods=['GET', 'POST'])
def website_settings():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':

        # ------------------------------------
        # Get text form values
        # ------------------------------------

        company_name = request.form.get('company_name')
        office_address = request.form.get('office_address')
        phone = request.form.get('phone')
        email = request.form.get('email')
        working_hours = request.form.get('working_hours')
        about_us = request.form.get('about_us')
        hero_title = request.form.get('hero_title')
        hero_subtitle = request.form.get('hero_subtitle')
        footer_text = request.form.get('footer_text')
        google_map = request.form.get('google_map')
        office_status = request.form.get('office_status')
        announcement = request.form.get('announcement')

        # ------------------------------------
        # Logo Upload
        # ------------------------------------

        logo = request.files.get('logo')

        if logo and logo.filename != '':

            logo_filename = secure_filename(logo.filename)

            logo.save(
                os.path.join(
                    app.config['LOGO_UPLOAD_FOLDER'],
                    logo_filename
                )
            )

            cursor.execute("""
                UPDATE website_settings
                SET logo=%s
                WHERE id=1
            """, (logo_filename,))

        # ------------------------------------
        # Hero Image Upload
        # ------------------------------------

        hero = request.files.get('hero_image')

        if hero and hero.filename != '':

            hero_filename = secure_filename(hero.filename)

            hero.save(
                os.path.join(
                    app.config['HERO_UPLOAD_FOLDER'],
                    hero_filename
                )
            )

            cursor.execute("""
                UPDATE website_settings
                SET hero_image=%s
                WHERE id=1
            """, (hero_filename,))

        # ------------------------------------
        # Update Website Text Settings
        # ------------------------------------

        cursor.execute("""
            UPDATE website_settings
            SET
                company_name=%s,
                office_address=%s,
                phone=%s,
                email=%s,
                working_hours=%s,
                about_us=%s,
                hero_title=%s,
                hero_subtitle=%s,
                footer_text=%s,
                google_map=%s,
                office_status=%s,
                announcement=%s
            WHERE id=1
        """, (
            company_name,
            office_address,
            phone,
            email,
            working_hours,
            about_us,
            hero_title,
            hero_subtitle,
            footer_text,
            google_map,
            office_status,
            announcement
        ))

        db.commit()

        flash(
            "Website settings updated successfully.",
            "success"
        )

    # ------------------------------------
    # Load Current Settings
    # ------------------------------------

    cursor.execute("""
        SELECT *
        FROM website_settings
        WHERE id=1
    """)

    settings = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        'website_settings.html',
        settings=settings
    )
@app.route('/admin/products')
def admin_products():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM products
        ORDER BY created_at DESC
    """)

    products = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'admin_products.html',
        products=products
    )

@app.route('/admin/products/add', methods=['GET', 'POST'])
def add_product():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    if request.method == 'POST':

        name = request.form.get(
            'name',
            ''
        ).strip()


        description = request.form.get(
            'description',
            ''
        ).strip()


        price = request.form.get(
            'price',
            ''
        ).strip()


        image = request.files.get('image')


        # -----------------------------
        # PRODUCT NAME REQUIRED
        # -----------------------------

        if not name:

            flash(
                'Product name is required.',
                'error'
            )

            return redirect(
                url_for('add_product')
            )


        # -----------------------------
        # IMAGE
        # -----------------------------

        image_filename = None


        if image and image.filename != '':

            image_filename = secure_filename(
                image.filename
            )


            image.save(
                os.path.join(
                    app.config[
                        'PRODUCT_UPLOAD_FOLDER'
                    ],
                    image_filename
                )
            )


        # -----------------------------
        # DATABASE
        # -----------------------------

        db = get_db()
        cursor = db.cursor()


        cursor.execute("""
            INSERT INTO products
            (
                name,
                description,
                price,
                image
            )
            VALUES
            (%s, %s, %s, %s)
        """, (

            name,

            description
            if description
            else None,

            price
            if price
            else None,

            image_filename

        ))


        db.commit()


        cursor.close()
        db.close()


        flash(
            'Product added successfully.',
            'success'
        )


        return redirect(
            url_for('admin_products')
        )


    return render_template(
        'add_product.html'
    )

@app.route(
    '/admin/products/edit/<int:product_id>',
    methods=['GET', 'POST']
)
def edit_product(product_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    db = get_db()


    # We need dictionary=True
    # because we use product['image']
    cursor = db.cursor(dictionary=True)


    # ---------------------------------
    # GET CURRENT PRODUCT
    # ---------------------------------

    cursor.execute("""
        SELECT *
        FROM products
        WHERE id=%s
    """, (
        product_id,
    ))


    product = cursor.fetchone()


    if not product:

        cursor.close()
        db.close()


        flash(
            'Product not found.',
            'error'
        )


        return redirect(
            url_for('admin_products')
        )


    # ---------------------------------
    # UPDATE PRODUCT
    # ---------------------------------

    if request.method == 'POST':

        name = request.form.get(
            'name',
            ''
        ).strip()


        description = request.form.get(
            'description',
            ''
        ).strip()


        price = request.form.get(
            'price',
            ''
        ).strip()


        image = request.files.get(
            'image'
        )


        # -----------------------------
        # VALIDATE NAME
        # -----------------------------

        if not name:

            cursor.close()
            db.close()


            flash(
                'Product name is required.',
                'error'
            )


            return redirect(
                url_for(
                    'edit_product',
                    product_id=product_id
                )
            )


        # -----------------------------
        # IMAGE
        # -----------------------------

        image_filename = product['image']


        if image and image.filename != '':

            image_filename = secure_filename(
                image.filename
            )


            image.save(
                os.path.join(
                    app.config[
                        'PRODUCT_UPLOAD_FOLDER'
                    ],
                    image_filename
                )
            )


        # -----------------------------
        # UPDATE DATABASE
        # -----------------------------

        cursor.execute("""
            UPDATE products
            SET
                name=%s,
                description=%s,
                price=%s,
                image=%s
            WHERE id=%s
        """, (

            name,

            description
            if description
            else None,

            price
            if price
            else None,

            image_filename,

            product_id

        ))


        db.commit()


        cursor.close()
        db.close()


        flash(
            'Product updated successfully.',
            'success'
        )


        return redirect(
            url_for('admin_products')
        )


    cursor.close()
    db.close()


    return render_template(
        'edit_product.html',
        product=product
    )

@app.route(
    '/admin/products/delete/<int:product_id>'
)
def delete_product(product_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    db = get_db()


    cursor = db.cursor(dictionary=True)


    # ---------------------------------
    # GET PRODUCT IMAGE
    # ---------------------------------

    cursor.execute("""
        SELECT image
        FROM products
        WHERE id=%s
    """, (
        product_id,
    ))


    product = cursor.fetchone()


    if not product:

        cursor.close()
        db.close()


        flash(
            'Product not found.',
            'error'
        )


        return redirect(
            url_for('admin_products')
        )


    # ---------------------------------
    # DELETE DATABASE RECORD
    # ---------------------------------

    cursor.execute("""
        DELETE FROM products
        WHERE id=%s
    """, (
        product_id,
    ))


    db.commit()


    # ---------------------------------
    # DELETE IMAGE FILE
    # ---------------------------------

    if product['image']:

        image_path = os.path.join(

            app.config[
                'PRODUCT_UPLOAD_FOLDER'
            ],

            product['image']

        )


        if os.path.exists(image_path):

            os.remove(image_path)


    cursor.close()
    db.close()


    flash(
        'Product deleted successfully.',
        'success'
    )


    return redirect(
        url_for('admin_products')
    )

@app.route('/admin/services')
def admin_services():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM services
        ORDER BY created_at DESC
    """)

    services = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'admin_services.html',
        services=services
    )

@app.route(
    '/admin/services/add',
    methods=['GET', 'POST']
)
def add_service():

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    if request.method == 'POST':

        title = request.form.get(
            'title',
            ''
        ).strip()


        description = request.form.get(
            'description',
            ''
        ).strip()


        icon = request.form.get(
            'icon',
            ''
        ).strip()


        price = request.form.get(
            'price',
            ''
        ).strip()


        # -----------------------------
        # TITLE REQUIRED
        # -----------------------------

        if not title:

            flash(
                'Service title is required.',
                'error'
            )

            return redirect(
                url_for('add_service')
            )


        db = get_db()
        cursor = db.cursor()


        cursor.execute("""
            INSERT INTO services
            (
                title,
                description,
                icon,
                price
            )
            VALUES
            (%s, %s, %s, %s)
        """, (

            title,

            description
            if description
            else None,

            icon
            if icon
            else None,

            price
            if price
            else None

        ))


        db.commit()


        cursor.close()
        db.close()


        flash(
            'Service added successfully.',
            'success'
        )


        return redirect(
            url_for('admin_services')
        )


    return render_template(
        'add_service.html'
    )

@app.route(
    '/admin/services/edit/<int:service_id>',
    methods=['GET', 'POST']
)
def edit_service(service_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    db = get_db()

    cursor = db.cursor(
        dictionary=True
    )


    cursor.execute("""
        SELECT *
        FROM services
        WHERE id=%s
    """, (
        service_id,
    ))


    service = cursor.fetchone()


    if not service:

        cursor.close()
        db.close()


        flash(
            'Service not found.',
            'error'
        )


        return redirect(
            url_for('admin_services')
        )


    if request.method == 'POST':

        title = request.form.get(
            'title',
            ''
        ).strip()


        description = request.form.get(
            'description',
            ''
        ).strip()


        icon = request.form.get(
            'icon',
            ''
        ).strip()


        price = request.form.get(
            'price',
            ''
        ).strip()


        if not title:

            cursor.close()
            db.close()


            flash(
                'Service title is required.',
                'error'
            )


            return redirect(
                url_for(
                    'edit_service',
                    service_id=service_id
                )
            )


        cursor.execute("""
            UPDATE services
            SET
                title=%s,
                description=%s,
                icon=%s,
                price=%s
            WHERE id=%s
        """, (

            title,

            description
            if description
            else None,

            icon
            if icon
            else None,

            price
            if price
            else None,

            service_id

        ))


        db.commit()


        cursor.close()
        db.close()


        flash(
            'Service updated successfully.',
            'success'
        )


        return redirect(
            url_for('admin_services')
        )


    cursor.close()
    db.close()


    return render_template(
        'edit_service.html',
        service=service
    )

@app.route(
    '/admin/services/delete/<int:service_id>'
)
def delete_service(service_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')


    db = get_db()

    cursor = db.cursor()


    cursor.execute("""
        DELETE FROM services
        WHERE id=%s
    """, (
        service_id,
    ))


    db.commit()


    cursor.close()
    db.close()


    flash(
        'Service deleted successfully.',
        'success'
    )


    return redirect(
        url_for('admin_services')
    )




@app.context_processor
def inject_website_settings():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM website_settings
        WHERE id = 1
    """)

    settings = cursor.fetchone()

    cursor.close()
    db.close()

    return {
        'settings': settings
    }







@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect('/')

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(    debug=True) 
