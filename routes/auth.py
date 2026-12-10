from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_db


def register_routes(app):
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT password, role FROM users WHERE username=%s",
                (username,)
            )
            user = cursor.fetchone()
            cursor.close()

            if user and check_password_hash(user[0], password):
                if user[1] == 'customer':
                    session['username'] = username
                    session['role'] = 'customer'
                    return redirect('/request')
                if user[1] == 'worker':
                    session['username'] = username
                    session['role'] = 'worker'
                    return redirect('/worker/dashboard')

            flash('Invalid username or password.', 'error')

        return render_template('login.html')

    @app.route('/worker/login', methods=['GET', 'POST'])
    def worker_login():
        if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT password, role FROM users WHERE username=%s",
                (username,)
            )
            user = cursor.fetchone()
            cursor.close()

            if user and check_password_hash(user[0], password) and user[1] == 'worker':
                session['username'] = username
                session['role'] = 'worker'
                return redirect('/worker/dashboard')

            flash('Invalid worker credentials.', 'error')

        return render_template('worker_login.html')

    @app.route('/weighcare-admin', methods=['GET', 'POST'])
    def login2():
        if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT password, role FROM users WHERE username=%s",
                (username,)
            )
            user = cursor.fetchone()
            cursor.close()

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

            cursor.execute(
                "SELECT id, account_status FROM customers WHERE username=%s",
                (username,)
            )
            customer = cursor.fetchone()

            if not customer:
                flash("Username not found. Please contact the office.", "error")
                cursor.close()
                return render_template("register.html")

            if customer['account_status'] == 'Activated':
                flash("Account already activated. Please login.", "error")
                cursor.close()
                return redirect(url_for("login"))

            hashed_password = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, 'customer')",
                (username, hashed_password)
            )
            cursor.execute(
                "UPDATE customers SET account_status='Activated' WHERE username=%s",
                (username,)
            )
            db.commit()
            cursor.close()

            flash("Account activated successfully. Please login.", "success")
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route('/activate_account', methods=['GET', 'POST'])
    def activate_account():
        if request.method == 'POST':
            username = request.form['username']
            phone = request.form['phone']
            password = request.form['password']
            confirm_password = request.form['confirm_password']

            if password != confirm_password:
                flash("Passwords do not match.", "error")
                return redirect(url_for('activate_account'))

            db = get_db()
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM customers WHERE username=%s AND phone=%s",
                (username, phone)
            )
            customer = cursor.fetchone()

            if not customer:
                cursor.close()
                flash("Invalid username or phone number.", "error")
                return redirect(url_for('activate_account'))

            cursor.execute("SELECT id FROM users WHERE username=%s", (username,))
            existing_user = cursor.fetchone()

            if existing_user:
                cursor.execute(
                    "UPDATE customers SET account_status='Activated' WHERE username=%s",
                    (username,)
                )
                db.commit()
                cursor.close()
                flash("Account already exists. Please login.", "success")
                return redirect(url_for('login'))

            hashed_password = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, 'customer')",
                (username, hashed_password)
            )
            cursor.execute(
                "UPDATE customers SET account_status='Activated' WHERE username=%s",
                (username,)
            )
            db.commit()
            cursor.close()

            flash("Account activated successfully. Please login.", "success")
            return redirect(url_for('login'))

        return render_template("activate_account.html")

    @app.route('/logout')
    def logout():
        session.clear()
        flash('You have been logged out successfully.', 'success')
        return redirect('/')
