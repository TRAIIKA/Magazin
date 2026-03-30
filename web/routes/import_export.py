import csv
import io
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_file
from flask_login import login_required, current_user
from web.models import Product, Customer
from web.database import db
from web.utils import log_action

bp = Blueprint('import_export', __name__, url_prefix='/import-export')

@bp.route('/')
@login_required
def index():
    if not current_user.is_admin():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    return render_template('import_export/index.html')

@bp.route('/export/products')
@login_required
def export_products():
    if not current_user.is_admin():
        return 'Доступ запрещён', 403
    products = Product.query.all()
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow(['id', 'name', 'description', 'price', 'stock', 'category_id', 'supplier_id', 'cost_price'])
    for p in products:
        writer.writerow([p.id, p.name, p.description, p.price, p.stock, p.category_id, p.supplier_id, p.cost_price])
    output.seek(0)
    log_action('export_products', f'Экспортировано {len(products)} товаров')
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')),
                     mimetype='text/csv', as_attachment=True,
                     download_name='products.csv')

@bp.route('/export/customers')
@login_required
def export_customers():
    if not current_user.is_admin():
        return 'Доступ запрещён', 403
    customers = Customer.query.all()
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow(['id', 'name', 'phone', 'email', 'address', 'bonus_points', 'total_spent'])
    for c in customers:
        writer.writerow([c.id, c.name, c.phone, c.email, c.address, c.bonus_points, c.total_spent])
    output.seek(0)
    log_action('export_customers', f'Экспортировано {len(customers)} клиентов')
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')),
                     mimetype='text/csv', as_attachment=True,
                     download_name='customers.csv')

@bp.route('/import/products', methods=['GET', 'POST'])
@login_required
def import_products():
    if not current_user.is_admin():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        file = request.files.get('file')
        if not file:
            flash('Файл не выбран', 'danger')
            return redirect(request.url)
        stream = io.StringIO(file.stream.read().decode('utf-8-sig'))
        reader = csv.reader(stream, delimiter=';')
        headers = next(reader)
        expected = ['name', 'description', 'price', 'stock', 'category_id', 'supplier_id', 'cost_price']
        if not all(h in headers for h in expected):
            flash('Неверный формат файла. Ожидаются колонки: ' + ', '.join(expected), 'danger')
            return redirect(request.url)
        imported = 0
        errors = []
        for row_num, row in enumerate(reader, start=2):
            try:
                data = dict(zip(headers, row))
                name = data['name']
                description = data.get('description', '')
                price = float(data['price'])
                stock = int(data['stock'])
                category_id = int(data['category_id']) if data['category_id'] else None
                supplier_id = int(data['supplier_id']) if data['supplier_id'] else None
                cost_price = float(data['cost_price']) if data['cost_price'] else None
                product = Product(
                    name=name,
                    description=description,
                    price=price,
                    stock=stock,
                    category_id=category_id,
                    supplier_id=supplier_id,
                    cost_price=cost_price
                )
                db.session.add(product)
                imported += 1
            except Exception as e:
                errors.append(f'Строка {row_num}: {str(e)}')
        if imported:
            db.session.commit()
            flash(f'Импортировано товаров: {imported}', 'success')
            log_action('import_products', f'Импортировано {imported} товаров')
        if errors:
            flash('Ошибки при импорте:<br>' + '<br>'.join(errors), 'danger')
        return redirect(url_for('products.list_products'))
    return render_template('import_export/import_products.html')