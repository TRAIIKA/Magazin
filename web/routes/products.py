from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from web.database import db
from web.models import Product, Category, Supplier
from web.utils import save_uploaded_file, log_action
import os

bp = Blueprint('products', __name__, url_prefix='/products')

def manager_required():
    if not current_user.is_manager():
        flash('Доступ запрещён. Требуется роль менеджера или администратора.', 'danger')
        return redirect(url_for('index'))

@bp.route('/')
@login_required
def list_products():
    products = Product.query.all()
    return render_template('products/list.html', products=products)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if not current_user.is_manager():
        return manager_required()
    categories = Category.query.all()
    suppliers = Supplier.query.all()
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        stock = int(request.form.get('stock'))
        category_id = request.form.get('category_id')
        supplier_id = request.form.get('supplier_id')

        file = request.files.get('image')
        image_path = save_uploaded_file(file)

        product = Product(
            name=name,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id if category_id else None,
            supplier_id=supplier_id if supplier_id else None,
            image=image_path
        )
        db.session.add(product)
        db.session.commit()
        log_action('add_product', f'Добавлен товар {name}')
        flash('Товар добавлен', 'success')
        return redirect(url_for('products.list_products'))
    return render_template('products/form.html', product=None, categories=categories, suppliers=suppliers)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    if not current_user.is_manager():
        return manager_required()
    product = Product.query.get_or_404(id)
    categories = Category.query.all()
    suppliers = Supplier.query.all()
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.stock = int(request.form.get('stock'))
        product.category_id = request.form.get('category_id') if request.form.get('category_id') else None
        product.supplier_id = request.form.get('supplier_id') if request.form.get('supplier_id') else None

        file = request.files.get('image')
        if file and file.filename:
            if product.image:
                old_path = os.path.join(current_app.root_path, 'static', product.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            product.image = save_uploaded_file(file)
        if request.form.get('delete_image') == 'on' and product.image:
            old_path = os.path.join(current_app.root_path, 'static', product.image)
            if os.path.exists(old_path):
                os.remove(old_path)
            product.image = None

        db.session.commit()
        log_action('edit_product', f'Изменён товар {product.name}')
        flash('Товар обновлён', 'success')
        return redirect(url_for('products.list_products'))
    return render_template('products/form.html', product=product, categories=categories, suppliers=suppliers)

@bp.route('/delete/<int:id>')
@login_required
def delete_product(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять товары', 'danger')
        return redirect(url_for('products.list_products'))
    product = Product.query.get_or_404(id)
    if product.image:
        file_path = os.path.join(current_app.root_path, 'static', product.image)
        if os.path.exists(file_path):
            os.remove(file_path)
    db.session.delete(product)
    db.session.commit()
    log_action('delete_product', f'Удалён товар {product.name}')
    flash('Товар удалён', 'success')
    return redirect(url_for('products.list_products'))