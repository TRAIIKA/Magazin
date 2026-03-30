from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from web.database import db
from web.models import Customer
from web.utils import save_uploaded_file, log_action
import os

bp = Blueprint('customers', __name__, url_prefix='/customers')

def manager_required():
    if not current_user.is_manager():
        flash('Доступ запрещён. Требуется роль менеджера или администратора.', 'danger')
        return redirect(url_for('index'))

@bp.route('/')
@login_required
def list_customers():
    customers = Customer.query.all()
    return render_template('customers/list.html', customers=customers)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    if not current_user.is_manager():
        return manager_required()
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        address = request.form.get('address')
        image_path = save_uploaded_file(request.files.get('image'))
        customer = Customer(
            name=name,
            phone=phone or None,
            email=email or None,
            address=address or None,
            image=image_path
        )
        db.session.add(customer)
        db.session.commit()
        log_action('add_customer', f'Добавлен клиент {name}')
        flash('Клиент добавлен', 'success')
        return redirect(url_for('customers.list_customers'))
    return render_template('customers/form.html', customer=None)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_customer(id):
    if not current_user.is_manager():
        return manager_required()
    customer = Customer.query.get_or_404(id)
    if request.method == 'POST':
        customer.name = request.form.get('name')
        customer.phone = request.form.get('phone') or None
        customer.email = request.form.get('email') or None
        customer.address = request.form.get('address') or None

        file = request.files.get('image')
        if file and file.filename:
            if customer.image:
                old_path = os.path.join(current_app.root_path, 'static', customer.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            customer.image = save_uploaded_file(file)

        if request.form.get('delete_image') == 'on' and customer.image:
            old_path = os.path.join(current_app.root_path, 'static', customer.image)
            if os.path.exists(old_path):
                os.remove(old_path)
            customer.image = None

        db.session.commit()
        log_action('edit_customer', f'Изменён клиент {customer.name}')
        flash('Клиент обновлён', 'success')
        return redirect(url_for('customers.list_customers'))
    return render_template('customers/form.html', customer=customer)

@bp.route('/delete/<int:id>')
@login_required
def delete_customer(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять клиентов', 'danger')
        return redirect(url_for('customers.list_customers'))
    customer = Customer.query.get_or_404(id)
    if customer.image:
        file_path = os.path.join(current_app.root_path, 'static', customer.image)
        if os.path.exists(file_path):
            os.remove(file_path)
    db.session.delete(customer)
    db.session.commit()
    log_action('delete_customer', f'Удалён клиент {customer.name}')
    flash('Клиент удалён', 'success')
    return redirect(url_for('customers.list_customers'))