from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import Promotion, Product, Category
from datetime import datetime
from web.utils import log_action

bp = Blueprint('promotions', __name__, url_prefix='/promotions')


@bp.before_request
@login_required
def admin_required():
    if not current_user.is_admin():
        flash('Доступ запрещён. Только администратор может управлять акциями.', 'danger')
        return redirect(url_for('index'))


@bp.route('/')
def list_promotions():
    promotions = Promotion.query.order_by(Promotion.start_date.desc()).all()
    return render_template('promotions/list.html', promotions=promotions)


@bp.route('/add', methods=['GET', 'POST'])
def add_promotion():
    if request.method == 'POST':
        name = request.form.get('name')
        promo_type = request.form.get('type')
        value = float(request.form.get('value'))
        start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d')
        end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d')
        applicable_to_all = 'applicable_to_all' in request.form
        product_id = request.form.get('product_id') if not applicable_to_all else None
        category_id = request.form.get('category_id') if not applicable_to_all else None

        if not applicable_to_all and product_id and category_id:
            flash('Нельзя одновременно привязать акцию к товару и категории. Выберите что-то одно.', 'danger')
            return redirect(url_for('promotions.add_promotion'))

        promotion = Promotion(
            name=name,
            type=promo_type,
            value=value,
            start_date=start_date,
            end_date=end_date,
            product_id=product_id,
            category_id=category_id,
            applicable_to_all=applicable_to_all
        )
        db.session.add(promotion)
        db.session.commit()
        log_action('add_promotion', f'Добавлена акция {name}')
        flash('Акция добавлена', 'success')
        return redirect(url_for('promotions.list_promotions'))

    products = Product.query.all()
    categories = Category.query.all()
    return render_template('promotions/form.html', products=products, categories=categories)


@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_promotion(id):
    promotion = Promotion.query.get_or_404(id)
    if request.method == 'POST':
        promotion.name = request.form.get('name')
        promotion.type = request.form.get('type')
        promotion.value = float(request.form.get('value'))
        promotion.start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d')
        promotion.end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d')
        applicable_to_all = 'applicable_to_all' in request.form
        promotion.applicable_to_all = applicable_to_all
        if not applicable_to_all:
            promotion.product_id = request.form.get('product_id') or None
            promotion.category_id = request.form.get('category_id') or None
        else:
            promotion.product_id = None
            promotion.category_id = None

        db.session.commit()
        log_action('edit_promotion', f'Изменена акция {promotion.name}')
        flash('Акция обновлена', 'success')
        return redirect(url_for('promotions.list_promotions'))

    products = Product.query.all()
    categories = Category.query.all()
    return render_template('promotions/form.html', promotion=promotion, products=products, categories=categories)


@bp.route('/delete/<int:id>')
def delete_promotion(id):
    promotion = Promotion.query.get_or_404(id)
    db.session.delete(promotion)
    db.session.commit()
    log_action('delete_promotion', f'Удалена акция {promotion.name}')
    flash('Акция удалена', 'success')
    return redirect(url_for('promotions.list_promotions'))