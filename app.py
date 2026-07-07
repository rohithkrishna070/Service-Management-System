from flask import Flask, render_template, request, redirect, session, flash
from flask import send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from dotenv import load_dotenv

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
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    'uploads',
    'repair_reports'
)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.secret_key = os.getenv("SECRET_KEY")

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
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/products')
def products():
    return render_template('products.html')

@app.route('/pricing')
def pricing():
    return render_template('pricing.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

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

@app.route('/login2', methods=['GET', 'POST'])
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

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE username=%s",
            (username,)
        )

        if cursor.fetchone():
            db.close()
            flash('Username already taken. Please choose another.', 'error')
            return render_template('register.html')
        hashed_password = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (username, hashed_password, 'customer')
        )

        db.commit()
        db.close()

        flash('Account created! Please log in.', 'success')
        return redirect('/login')

    return render_template('register.html')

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

        # Check if customer already exists
        cursor.execute(
            "SELECT id FROM customers WHERE username=%s LIMIT 1",
            (session['username'],)
        )

        customer = cursor.fetchone()

        if customer:
            customer_id = customer[0]
        else:
            cursor.execute("""
                INSERT INTO customers
                (name, phone, address, username)
                VALUES (%s,%s,%s,%s)
            """,
            (name, phone, address, session['username']))

            db.commit()
            customer_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO repair_requests
            (customer_id, machine_type, problem, status, preferred_date)
            VALUES (%s,%s,%s,%s,%s)
        """,
        (
            customer_id,
            machine_type,
            problem,
            'Pending',
            preferred_date
        ))

        db.commit()
        db.close()

        flash(
            'Your service request was submitted successfully!',
            'success'
        )

        return redirect('/my_requests')

    return render_template('request.html')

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
        repair_documents.file_name
    FROM repair_requests

    JOIN customers
        ON customers.id = repair_requests.customer_id

    LEFT JOIN repair_documents
        ON repair_documents.repair_request_id = repair_requests.id

    WHERE customers.name LIKE %s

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


@app.route('/delete_worker/<int:id>')
def delete_worker(id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM workers WHERE id=%s",
        (id,)
    )

    db.commit()
    db.close()

    flash('Worker removed.', 'success')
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
        SELECT rr.id,
               rr.machine_type,
               rr.problem,
               rr.status,
               rr.preferred_date,
               rd.file_name
        FROM repair_requests rr
        JOIN customers c ON rr.customer_id = c.id
        LEFT JOIN repair_documents rd
        ON rd.repair_request_id = rr.id
        WHERE c.username = %s
        ORDER BY rr.id DESC
    """, (session['username'],))

    requests = cursor.fetchall()
    db.close()

    return render_template('my_requests.html', requests=requests)

@app.route('/upload_document/<int:request_id>',
           methods=['GET', 'POST'])
def upload_document(request_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    if request.method == 'POST':

        file = request.files.get('document')

        if not file or file.filename == '':
            flash('Please select a file.', 'error')
            return redirect(request.url)

        if file and allowed_file(file.filename):

            filename = f"{request_id}_{secure_filename(file.filename)}"

            filepath = os.path.join(
                app.config['UPLOAD_FOLDER'],
                filename
            )

            # connect database
            db = get_db()
            cursor = db.cursor()

            # check if old document exists
            cursor.execute("""
                SELECT file_name
                FROM repair_documents
                WHERE repair_request_id=%s
            """, (request_id,))

            old_doc = cursor.fetchone()

            # delete old file if exists
            if old_doc:
                old_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    old_doc[0]
                )

                if os.path.exists(old_path):
                    os.remove(old_path)

            # save new file
            file.save(filepath)

            # insert/update database
            cursor.execute("""
                INSERT INTO repair_documents
                (repair_request_id, file_name)
                VALUES (%s,%s)
                ON DUPLICATE KEY UPDATE
                file_name=%s
            """, (request_id, filename, filename))

            db.commit()
            db.close()

            flash(
                'Document uploaded successfully.',
                'success'
            )

            return redirect('/admin/requests')

        flash('Invalid file type.', 'error')

    return render_template(
        'upload_document.html',
        request_id=request_id
    )

@app.route('/download_document/<int:request_id>')
def download_document(request_id):

    if 'role' not in session:
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT file_name
        FROM repair_documents
        WHERE repair_request_id=%s
    """, (request_id,))

    doc = cursor.fetchone()
    db.close()

    if not doc:
        return "Document not found"

    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        doc['file_name'],
        as_attachment=True
    )

@app.route('/delete_document/<int:request_id>')
def delete_document(request_id):

    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT file_name
        FROM repair_documents
        WHERE repair_request_id=%s
    """, (request_id,))

    doc = cursor.fetchone()

    if doc:

        filepath = os.path.join(
            app.config['UPLOAD_FOLDER'],
            doc['file_name']
        )

        if os.path.exists(filepath):
            os.remove(filepath)

        cursor.execute("""
            DELETE FROM repair_documents
            WHERE repair_request_id=%s
        """, (request_id,))

        db.commit()

    db.close()

    flash('Document deleted successfully.', 'success')

    return redirect('/admin/requests')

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
    app.run(host='0.0.0.0', port=5000,debug=True)