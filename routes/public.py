from flask import render_template
from db import get_db


def register_routes(app):
    @app.route('/')
    def home():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM website_settings WHERE id=1")
        settings = cursor.fetchone()

        cursor.execute("SELECT * FROM services ORDER BY created_at DESC")
        services = cursor.fetchall()

        cursor.close()
        return render_template('index.html', settings=settings, services=services)

    @app.route('/about')
    def about():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM website_settings WHERE id=1")
        settings = cursor.fetchone()

        cursor.execute("SELECT * FROM services ORDER BY created_at DESC")
        services = cursor.fetchall()

        cursor.close()
        return render_template('about.html', settings=settings, services=services)

    @app.route('/products')
    def products():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM products ORDER BY created_at DESC")
        products = cursor.fetchall()

        cursor.close()
        return render_template('products.html', products=products)

    @app.route('/pricing')
    def pricing():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM pricing ORDER BY created_at DESC")
        pricing_items = cursor.fetchall()

        cursor.close()
        return render_template('pricing.html', pricing_items=pricing_items)

    @app.route('/contact')
    def contact():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM website_settings WHERE id=1")
        settings = cursor.fetchone()

        cursor.close()
        return render_template('contact.html', settings=settings)
