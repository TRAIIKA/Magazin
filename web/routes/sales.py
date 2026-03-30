from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from web.database import db
from web.models import Product, Customer, Category, Sale, SaleItem, Promotion
from datetime import datetime
from web.utils import generate_qr_code, log_action

bp = Blueprint('sales', __name__, url_prefix='/sales')


def get_discount_for_product(product_id, category_id):
    """
    Возвращает кортеж (тип скидки, значение) для товара.
    Тип: 'percent' или 'fixed'.
    Если скидки нет, возвращает None.
    """
    now = datetime.utcnow()
    promotions = Promotion.query.filter(
        Promotion.start_date <= now,
        Promotion.end_date >= now
    ).all()

    applicable = []
    for promo in promotions:
        if promo.applicable_to_all:
            applicable.append(promo)
        elif promo.product_id == product_id:
            applicable.append(promo)
        elif promo.category_id == category_id:
            applicable.append(promo)

    if not applicable:
        return None

    applicable.sort(key=lambda x: (
        x.product_id is None,
        x.category_id is None,
        -x.value if x.type == 'percent' else -x.value
    ))
    best = applicable[0]
    return (best.type, best.value)


@bp.route('/')
@login_required
def list_sales():
    sales = Sale.query.order_by(Sale.date.desc()).all()
    return render_template('sales/list.html', sales=sales)


@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_sale():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id') or None

        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        discounts = request.form.getlist('discount[]')

        if not product_ids:
            flash('Не добавлено ни одного товара', 'danger')
            return redirect(url_for('sales.create_sale'))

        sale = Sale(customer_id=customer_id, user_id=current_user.id)
        db.session.add(sale)
        db.session.commit()

        total = 0.0

        for i in range(len(product_ids)):
            product_id = int(product_ids[i])
            quantity = int(quantities[i])
            manual_discount = float(discounts[i]) if i < len(discounts) else 0.0

            product = Product.query.get(product_id)
            if not product or product.stock < quantity:
                flash(f'Недостаточно товара "{product.name}" на складе', 'danger')
                db.session.delete(sale)
                db.session.commit()
                return redirect(url_for('sales.create_sale'))

            promo_discount = get_discount_for_product(product.id, product.category_id)
            if promo_discount:
                promo_type, promo_value = promo_discount
                if promo_type == 'percent':
                    discount_amount = product.price * (promo_value / 100) * quantity
                else:
                    discount_amount = promo_value * quantity
                total_discount = max(discount_amount, manual_discount)
            else:
                total_discount = manual_discount

            item_total = product.price * quantity - total_discount
            if item_total < 0:
                item_total = 0

            item = SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                quantity=quantity,
                price=product.price,
                discount=total_discount
            )
            db.session.add(item)
            product.stock -= quantity
            total += item_total

        sale.total = total
        db.session.commit()

        if sale.customer:
            earned_points = int(total / current_app.config.get('BONUS_RATE', 100))
            sale.customer.bonus_points += earned_points
            sale.customer.total_spent += total
            db.session.commit()
            flash(f'Начислено {earned_points} бонусных баллов!', 'info')

        log_action('create_sale', f'Продажа #{sale.id} на сумму {sale.total}')
        flash('Продажа создана', 'success')
        return redirect(url_for('sales.invoice', id=sale.id))

    products = Product.query.filter(Product.stock > 0).all()
    customers = Customer.query.all()
    categories = Category.query.all()

    products_json = [
        {
            'id': p.id,
            'name': p.name,
            'price': p.price,
            'stock': p.stock,
            'category_id': p.category_id
        }
        for p in products
    ]

    return render_template('sales/create.html',
                           products=products_json,
                           customers=customers,
                           categories=categories)


@bp.route('/invoice/<int:id>')
@login_required
def invoice(id):
    sale = Sale.query.get_or_404(id)
    qr_url = url_for('sales.invoice', id=sale.id, _external=True)
    qr_code = generate_qr_code(qr_url)
    return render_template('sales/invoice.html', sale=sale, qr_code=qr_code)