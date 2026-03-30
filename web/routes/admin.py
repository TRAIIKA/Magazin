from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import User, Sale, Product
from web.models import Category, Supplier
from web.models import SupportMessage
from web.utils import log_action
from datetime import datetime

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.before_request
@login_required
def admin_required():
    if not current_user.is_admin():
        flash('Доступ запрещён. Требуется роль администратора.', 'danger')
        return redirect(url_for('index'))

@bp.route('/')
def dashboard():
    total_users = User.query.count()
    total_sales = Sale.query.count()
    total_revenue = db.session.query(db.func.sum(Sale.total)).scalar() or 0
    low_stock = Product.query.filter(Product.stock < 10).count()
    low_stock_products = Product.query.filter(Product.stock < 10).all()
    categories_count = Category.query.count()
    suppliers_count = Supplier.query.count()
    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_sales=total_sales,
                           total_revenue=total_revenue,
                           low_stock=low_stock,
                           categories_count=categories_count,
                           suppliers_count=suppliers_count,
                           low_stock_products=low_stock_products)

@bp.route('/users')
def users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@bp.route('/users/add', methods=['GET', 'POST'])
def add_user():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        
        if not username or not password:
            flash('Логин и пароль обязательны', 'danger')
            user_data = User(username=username, full_name=full_name, role=role, email=email)
            return render_template('admin/user_form.html', user=user_data)
        
        existing = User.query.filter_by(username=username).first()
        if existing:
            flash('Пользователь с таким логином уже существует', 'danger')
            user_data = User(username=username, full_name=full_name, role=role, email=email)
            return render_template('admin/user_form.html', user=user_data)
        
        user = User(username=username, role=role, full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        log_action('add_user', f'Создан пользователь {username}')
        flash('Пользователь создан', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/user_form.html', user=None)

@bp.route('/users/edit/<int:id>', methods=['GET', 'POST'])
def edit_user(id):
    user = User.query.get_or_404(id)
    if request.method == 'POST':
        username = request.form.get('username')
        role = request.form.get('role')
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if username != user.username:
            existing = User.query.filter_by(username=username).first()
            if existing:
                flash('Этот логин уже занят другим пользователем', 'danger')
                return render_template('admin/user_form.html', user=user)
        
        user.username = username
        user.role = role
        user.full_name = full_name
        user.email = email
        if password:
            user.set_password(password)
        db.session.commit()
        log_action('edit_user', f'Изменён пользователь {username}')
        flash('Пользователь обновлён', 'success')
        return redirect(url_for('admin.users'))
    return render_template('admin/user_form.html', user=user)

@bp.route('/users/delete/<int:id>')
def delete_user(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('Вы не можете удалить самого себя', 'danger')
        return redirect(url_for('admin.users'))
    db.session.delete(user)
    db.session.commit()
    log_action('delete_user', f'Удалён пользователь {user.username}')
    flash('Пользователь удалён', 'success')
    return redirect(url_for('admin.users'))

@bp.route('/support')
def support_messages():
    messages = SupportMessage.query.order_by(SupportMessage.created_at.desc()).all()
    return render_template('admin/support.html', messages=messages)

@bp.route('/support/reply/<int:id>', methods=['POST'])
def support_reply(id):
    message = SupportMessage.query.get_or_404(id)
    reply_text = request.form.get('reply')
    if reply_text:
        message.reply = reply_text
        message.status = 'replied'
        message.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Ответ сохранён', 'success')
    else:
        flash('Введите текст ответа', 'danger')
    return redirect(url_for('admin.support_messages'))