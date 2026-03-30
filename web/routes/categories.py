from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import Category
from web.utils import log_action

bp = Blueprint('categories', __name__, url_prefix='/categories')

@bp.route('/')
@login_required
def list_categories():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    categories = Category.query.all()
    return render_template('categories/list.html', categories=categories)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_category():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        if Category.query.filter_by(name=name).first():
            flash('Категория с таким именем уже существует', 'danger')
        else:
            category = Category(name=name, description=description)
            db.session.add(category)
            db.session.commit()
            log_action('add_category', f'Добавлена категория {name}')
            flash('Категория добавлена', 'success')
            return redirect(url_for('categories.list_categories'))
    return render_template('categories/form.html', category=None)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_category(id):
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    category = Category.query.get_or_404(id)
    if request.method == 'POST':
        category.name = request.form.get('name')
        category.description = request.form.get('description')
        db.session.commit()
        log_action('edit_category', f'Изменена категория {category.name}')
        flash('Категория обновлена', 'success')
        return redirect(url_for('categories.list_categories'))
    return render_template('categories/form.html', category=category)

@bp.route('/delete/<int:id>')
@login_required
def delete_category(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять категории', 'danger')
        return redirect(url_for('categories.list_categories'))
    category = Category.query.get_or_404(id)
    if category.products:
        flash('Невозможно удалить категорию, так как она содержит товары', 'danger')
        return redirect(url_for('categories.list_categories'))
    db.session.delete(category)
    db.session.commit()
    log_action('delete_category', f'Удалена категория {category.name}')
    flash('Категория удалена', 'success')
    return redirect(url_for('categories.list_categories'))