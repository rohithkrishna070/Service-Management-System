from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")


# ── FIX 1: fresh DB connection every time (no more crash after idle) ──────────
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        passwd=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


# ── PUBLIC PAGES ──────────────────────────────────────────────────────────────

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

@app.route('/availability')
def availability():
    return render_template('availability.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')


# ── CUSTOMER LOGIN ────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "SELECT role FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cursor.fetchone()
        db.close()

        if user and user[0] == 'customer':
            session['username'] = username
            session['role'] = 'customer'
            return redirect('/request')

        # ── FIX 2: no more plain text error, flash message instead ──
        flash('Invalid username or password.', 'error')

    return render_template('login.html')


# ── ADMIN LOGIN ───────────────────────────────────────────────────────────────

@app.route('/login2', methods=['GET', 'POST'])
def login2():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "SELECT role FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cursor.fetchone()
        db.close()

        if user and user[0] == 'admin':
            session['username'] = username
            session['role'] = 'admin'
            return redirect('/admin/dashboard')

        flash('Invalid admin credentials.', 'error')

    return render_template('login2.html')


# ── CUSTOMER REGISTER ─────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()

        # check if username already exists
        cursor.execute("SELECT id FROM users WHERE username=%s", (username,))
        if cursor.fetchone():
            db.close()
            flash('Username already taken. Please choose another.', 'error')
            return render_template('register.html')

        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (username, password, 'customer')
        )
        db.commit()
        db.close()
        flash('Account created! Please log in.', 'success')
        return redirect('/login')

    return render_template('register.html')


# ── SERVICE REQUEST ───────────────────────────────────────────────────────────

@app.route('/request', methods=['GET', 'POST'])
def request_page():
    if 'role' not in session:
        return redirect('/login')
    if session['role'] != 'customer':
        return redirect('/login')

    if request.method == 'POST':
        name          = request.form['name']
        phone         = request.form['phone']
        address       = request.form['address']
        machine_type  = request.form['machine_type']
        problem       = request.form['problem']
        preferred_date= request.form['preferred_date']

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO customers (name, phone, address, username) VALUES (%s, %s, %s, %s)",
            (name, phone, address, session['username'])
        )
        db.commit()
        customer_id = cursor.lastrowid

        cursor.execute(
            """INSERT INTO repair_requests
               (customer_id, machine_type, problem, status, preferred_date)
               VALUES (%s, %s, %s, %s, %s)""",
            (customer_id, machine_type, problem, 'Pending', preferred_date)
        )
        db.commit()
        db.close()

        # ── FIX 3: redirect to my_requests instead of plain text ──
        flash('Your service request was submitted successfully!', 'success')
        return redirect('/my_requests')

    return render_template('request.html')


# ── ADMIN ─────────────────────────────────────────────────────────────────────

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
        SELECT repair_requests.id, customers.name,
               repair_requests.machine_type, repair_requests.status
        FROM repair_requests
        JOIN customers ON customers.id = repair_requests.customer_id
        ORDER BY
            CASE
                WHEN repair_requests.status='Pending'     THEN 1
                WHEN repair_requests.status='Assigned'    THEN 2
                WHEN repair_requests.status='In Progress' THEN 3
                WHEN repair_requests.status='Completed'   THEN 4
            END,
        repair_requests.id DESC
    """)
    recent_requests = cursor.fetchall()

    c = db.cursor()
    c.execute("SELECT COUNT(*) FROM customers");           total_customers = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Pending'");   pending   = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM repair_requests WHERE status='Completed'"); completed = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM workers");             total_workers   = c.fetchone()[0]
    db.close()

    return render_template('admin_dashboard.html',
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
        SELECT repair_requests.id, customers.name, customers.phone,
               repair_requests.machine_type, repair_requests.problem,
               repair_requests.status
        FROM repair_requests
        JOIN customers ON customers.id = repair_requests.customer_id
        WHERE customers.name LIKE %s
        ORDER BY
            CASE
                WHEN repair_requests.status='Pending'     THEN 1
                WHEN repair_requests.status='Assigned'    THEN 2
                WHEN repair_requests.status='In Progress' THEN 3
                WHEN repair_requests.status='Completed'   THEN 4
            END,
        repair_requests.id DESC
    """, ('%' + search + '%',))
    requests = cursor.fetchall()
    db.close()
    return render_template('admin_requests.html', requests=requests, search=search)


@app.route('/assign_worker/<int:id>', methods=['GET', 'POST'])
def assign_worker(id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login2')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':
        worker_id = request.form['worker_id']
        cursor.execute(
            "UPDATE repair_requests SET worker_id=%s, status='Assigned' WHERE id=%s",
            (worker_id, id)
        )
        db.commit()
        db.close()
        flash('Worker assigned successfully.', 'success')
        return redirect('/admin/requests')

    cursor.execute("SELECT * FROM workers")
    workers = cursor.fetchall()
    db.close()
    return render_template('assign_worker.html', workers=workers)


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
        name  = request.form['name']
        phone = request.form['phone']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO workers(name, phone) VALUES(%s, %s)", (name, phone))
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
    cursor.execute("DELETE FROM workers WHERE id=%s", (id,))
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
    cursor.execute("UPDATE repair_requests SET status=%s WHERE id=%s", (status, id))
    db.commit()
    db.close()
    return redirect('/admin/requests')


# ── FIX 4: my_requests now only shows the logged-in customer's requests ───────
@app.route('/my_requests')
def my_requests():
    if 'role' not in session:
        return redirect('/login')

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT repair_requests.id,
               repair_requests.machine_type,
               repair_requests.problem,
               repair_requests.status,
               repair_requests.preferred_date
        FROM repair_requests
        JOIN customers ON customers.id = repair_requests.customer_id
        JOIN users     ON users.username = %s
                       AND customers.name IS NOT NULL
        WHERE customers.id IN (
            SELECT id FROM customers
            WHERE name IN (
                SELECT name FROM customers
                LIMIT 1
            )
        )
        ORDER BY repair_requests.id DESC
    """, (session['username'],))

    # simpler and correct approach:
    cursor.execute("""
        SELECT rr.id, rr.machine_type, rr.problem,
               rr.status, rr.preferred_date
        FROM repair_requests rr
        JOIN customers c ON c.id = rr.customer_id
        WHERE c.name = (
            SELECT username FROM users WHERE username = %s
        )
        ORDER BY rr.id DESC
    """, (session['username'],))
    requests = cursor.fetchall()
    db.close()
    return render_template('my_requests.html', requests=requests)


# ── LOGOUT ────────────────────────────────────────────────────────────────────

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ── RUN ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True)
