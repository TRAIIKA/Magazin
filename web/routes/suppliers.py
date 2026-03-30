from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import Supplier
from web.utils import log_action

bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')

@bp.route('/')
@login_required
def list_suppliers():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    suppliers = Supplier.query.all()
    return render_template('suppliers/list.html', suppliers=suppliers)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_supplier():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form.get('name')
        contact_person = request.form.get('contact_person')
        phone = request.form.get('phone')
        email = request.form.get('email')
        address = request.form.get('address')
        supplier = Supplier(name=name, contact_person=contact_person, phone=phone, email=email, address=address)
        db.session.add(supplier)
        db.session.commit()
        log_action('add_supplier', f'Добавлен поставщик {name}')
        flash('Поставщик добавлен', 'success')
        return redirect(url_for('suppliers.list_suppliers'))
    return render_template('suppliers/form.html', supplier=None)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_supplier(id):
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    supplier = Supplier.query.get_or_404(id)
    if request.method == 'POST':
        supplier.name = request.form.get('name')
        supplier.contact_person = request.form.get('contact_person')
        supplier.phone = request.form.get('phone')
        supplier.email = request.form.get('email')
        supplier.address = request.form.get('address')
        db.session.commit()
        log_action('edit_supplier', f'Изменён поставщик {supplier.name}')
        flash('Поставщик обновлён', 'success')
        return redirect(url_for('suppliers.list_suppliers'))
    return render_template('suppliers/form.html', supplier=supplier)

@bp.route('/delete/<int:id>')
@login_required
def delete_supplier(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять поставщиков', 'danger')
        return redirect(url_for('suppliers.list_suppliers'))
    supplier = Supplier.query.get_or_404(id)
    if supplier.products:
        flash('Невозможно удалить поставщика, так как он связан с товарами', 'danger')
        return redirect(url_for('suppliers.list_suppliers'))
    db.session.delete(supplier)
    db.session.commit()
    log_action('delete_supplier', f'Удалён поставщик {supplier.name}')
    flash('Поставщик удалён', 'success')
    return redirect(url_for('suppliers.list_suppliers'))