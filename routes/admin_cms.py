import os
from flask import current_app, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename
from db import get_db
from utils import admin_required, allowed_file
from services.cache import invalidate_cache
# inside POST after db.commit():
invalidate_cache('website_settings')

def register_routes(app):
    @app.route('/admin/website-settings', methods=['GET', 'POST'])
    @admin_required
    def website_settings():
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == 'POST':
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

            logo = request.files.get('logo')
            if logo and logo.filename != '' and allowed_file(logo.filename):
                logo_filename = secure_filename(logo.filename)
                logo.save(os.path.join(current_app.config['LOGO_UPLOAD_FOLDER'], logo_filename))
                cursor.execute(
                    "UPDATE website_settings SET logo=%s WHERE id=1",
                    (logo_filename,)
                )

            hero = request.files.get('hero_image')
            if hero and hero.filename != '' and allowed_file(hero.filename):
                hero_filename = secure_filename(hero.filename)
                hero.save(os.path.join(current_app.config['HERO_UPLOAD_FOLDER'], hero_filename))
                cursor.execute(
                    "UPDATE website_settings SET hero_image=%s WHERE id=1",
                    (hero_filename,)
                )

            cursor.execute(
                """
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
                """,
                (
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
                    announcement,
                )
            )
            db.commit()
            flash("Website settings updated successfully.", "success")

        cursor.execute("SELECT * FROM website_settings WHERE id=1")
        settings = cursor.fetchone()
        cursor.close()

        return render_template('website_settings.html', settings=settings)

    @app.route('/admin/products')
    @admin_required
    def admin_products():
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products ORDER BY created_at DESC")
        products = cursor.fetchall()
        cursor.close()

        return render_template('admin_products.html', products=products)

    @app.route('/admin/products/add', methods=['GET', 'POST'])
    @admin_required
    def add_product():
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            price = request.form.get('price', '').strip()
            image = request.files.get('image')

            if not name:
                flash('Product name is required.', 'error')
                return redirect(url_for('add_product'))

            image_filename = None
            if image and image.filename != '' and allowed_file(image.filename):
                image_filename = secure_filename(image.filename)
                image.save(
                    os.path.join(current_app.config['PRODUCT_UPLOAD_FOLDER'], image_filename)
                )

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """
                INSERT INTO products (name, description, price, image)
                VALUES (%s, %s, %s, %s)
                """,
                (name, description or None, price or None, image_filename)
            )
            db.commit()
            cursor.close()

            flash('Product added successfully.', 'success')
            return redirect(url_for('admin_products'))

        return render_template('add_product.html')

    @app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
    @admin_required
    def edit_product(product_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM products WHERE id=%s", (product_id,))
        product = cursor.fetchone()

        if not product:
            cursor.close()
            flash('Product not found.', 'error')
            return redirect(url_for('admin_products'))

        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            price = request.form.get('price', '').strip()
            image = request.files.get('image')

            if not name:
                cursor.close()
                flash('Product name is required.', 'error')
                return redirect(url_for('edit_product', product_id=product_id))

            image_filename = product['image']
            if image and image.filename != '' and allowed_file(image.filename):
                image_filename = secure_filename(image.filename)
                image.save(
                    os.path.join(current_app.config['PRODUCT_UPLOAD_FOLDER'], image_filename)
                )

            cursor.execute(
                """
                UPDATE products
                SET name=%s, description=%s, price=%s, image=%s
                WHERE id=%s
                """,
                (name, description or None, price or None, image_filename, product_id)
            )
            db.commit()
            cursor.close()

            flash('Product updated successfully.', 'success')
            return redirect(url_for('admin_products'))

        cursor.close()
        return render_template('edit_product.html', product=product)

    @app.route('/admin/products/delete/<int:product_id>')
    @admin_required
    def delete_product(product_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT image FROM products WHERE id=%s", (product_id,))
        product = cursor.fetchone()

        if not product:
            cursor.close()
            flash('Product not found.', 'error')
            return redirect(url_for('admin_products'))

        cursor.execute("DELETE FROM products WHERE id=%s", (product_id,))
        db.commit()

        if product['image']:
            image_path = os.path.join(
                current_app.config['PRODUCT_UPLOAD_FOLDER'],
                product['image']
            )
            if os.path.exists(image_path):
                os.remove(image_path)

        cursor.close()
        flash('Product deleted successfully.', 'success')
        return redirect(url_for('admin_products'))

    @app.route('/admin/services')
    @admin_required
    def admin_services():
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM services ORDER BY created_at DESC")
        services = cursor.fetchall()
        cursor.close()

        return render_template('admin_services.html', services=services)

    @app.route('/admin/services/add', methods=['GET', 'POST'])
    @admin_required
    def add_service():
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            icon = request.form.get('icon', '').strip()
            price = request.form.get('price', '').strip()

            if not title:
                flash('Service title is required.', 'error')
                return redirect(url_for('add_service'))

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """
                INSERT INTO services (title, description, icon, price)
                VALUES (%s, %s, %s, %s)
                """,
                (title, description or None, icon or None, price or None)
            )
            db.commit()
            cursor.close()

            flash('Service added successfully.', 'success')
            return redirect(url_for('admin_services'))

        return render_template('add_service.html')

    @app.route('/admin/services/edit/<int:service_id>', methods=['GET', 'POST'])
    @admin_required
    def edit_service(service_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM services WHERE id=%s", (service_id,))
        service = cursor.fetchone()

        if not service:
            cursor.close()
            flash('Service not found.', 'error')
            return redirect(url_for('admin_services'))

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            icon = request.form.get('icon', '').strip()
            price = request.form.get('price', '').strip()

            if not title:
                cursor.close()
                flash('Service title is required.', 'error')
                return redirect(url_for('edit_service', service_id=service_id))

            cursor.execute(
                """
                UPDATE services
                SET title=%s, description=%s, icon=%s, price=%s
                WHERE id=%s
                """,
                (title, description or None, icon or None, price or None, service_id)
            )
            db.commit()
            cursor.close()

            flash('Service updated successfully.', 'success')
            return redirect(url_for('admin_services'))

        cursor.close()
        return render_template('edit_service.html', service=service)

    @app.route('/admin/services/delete/<int:service_id>')
    @admin_required
    def delete_service(service_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM services WHERE id=%s", (service_id,))
        db.commit()
        cursor.close()

        flash('Service deleted successfully.', 'success')
        return redirect(url_for('admin_services'))

    @app.route('/admin/pricing')
    @admin_required
    def admin_pricing():
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM pricing ORDER BY created_at DESC")
        pricing_items = cursor.fetchall()
        cursor.close()

        return render_template('admin_pricing.html', pricing=pricing_items)

    @app.route('/admin/pricing/add', methods=['GET', 'POST'])
    @admin_required
    def add_pricing():
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            price = request.form.get('price')

            if not title:
                flash('Pricing title is required.', 'error')
                return redirect(url_for('add_pricing'))

            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "INSERT INTO pricing (title, description, price) VALUES (%s, %s, %s)",
                (title, description or None, price or None)
            )
            db.commit()
            cursor.close()

            flash('Pricing item added successfully.', 'success')
            return redirect(url_for('admin_pricing'))

        return render_template('add_pricing.html')

    @app.route('/admin/pricing/edit/<int:pricing_id>', methods=['GET', 'POST'])
    @admin_required
    def edit_pricing(pricing_id):
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM pricing WHERE id=%s", (pricing_id,))
        pricing_item = cursor.fetchone()

        if not pricing_item:
            cursor.close()
            flash('Pricing item not found.', 'error')
            return redirect(url_for('admin_pricing'))

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            price = request.form.get('price')

            if not title:
                cursor.close()
                flash('Pricing title is required.', 'error')
                return redirect(url_for('edit_pricing', pricing_id=pricing_id))

            cursor.execute(
                """
                UPDATE pricing
                SET title=%s, description=%s, price=%s
                WHERE id=%s
                """,
                (title, description or None, price or None, pricing_id)
            )
            db.commit()
            cursor.close()

            flash('Pricing item updated successfully.', 'success')
            return redirect(url_for('admin_pricing'))

        cursor.close()
        return render_template('edit_pricing.html', pricing_item=pricing_item)

    @app.route('/admin/pricing/delete/<int:pricing_id>')
    @admin_required
    def delete_pricing(pricing_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM pricing WHERE id=%s", (pricing_id,))
        db.commit()
        cursor.close()

        flash('Pricing item deleted successfully.', 'success')
        return redirect(url_for('admin_pricing'))
