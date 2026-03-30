from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import Purchase, PurchaseItem, Product, Supplier
from web.utils import log_action

bp = Blueprint('purchases', __name__, url_prefix='/purchases')

@bp.before_request
@login_required
def manager_required():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))

@bp.route('/')
def list_purchases():
    purchases = Purchase.query.order_by(Purchase.date.desc()).all()
    return render_template('purchases/list.html', purchases=purchases)

@bp.route('/add', methods=['GET', 'POST'])
def add_purchase():
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id')
        purchase = Purchase(supplier_id=supplier_id)
        db.session.add(purchase)
        db.session.commit()

        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        cost_prices = request.form.getlist('cost_price[]')
        total = 0.0

        for i in range(len(product_ids)):
            product_id = int(product_ids[i])
            quantity = int(quantities[i])
            cost_price = float(cost_prices[i])
            item_total = quantity * cost_price
            total += item_total

            item = PurchaseItem(
                purchase_id=purchase.id,
                product_id=product_id,
                quantity=quantity,
                cost_price=cost_price
            )
            db.session.add(item)

            product = Product.query.get(product_id)
            if product:
                product.stock += quantity
                old_cost = product.cost_price or 0
                old_stock = product.stock - quantity
                if old_stock > 0:
                    new_cost = (old_cost * old_stock + cost_price * quantity) / product.stock
                else:
                    new_cost = cost_price
                product.cost_price = new_cost

        purchase.total = total
        db.session.commit()
        log_action('add_purchase', f'Добавлена поставка #{purchase.id} на сумму {total}')
        flash('Поставка добавлена', 'success')
        return redirect(url_for('purchases.list_purchases'))

    suppliers = Supplier.query.all()
    products = Product.query.all()
    return render_template('purchases/form.html', suppliers=suppliers, products=products)

@bp.route('/view/<int:id>')
def view_purchase(id):
    purchase = Purchase.query.get_or_404(id)
    return render_template('purchases/show.html', purchase=purchase)

@bp.route('/delete/<int:id>')
def delete_purchase(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять поставки', 'danger')
        return redirect(url_for('purchases.list_purchases'))
    purchase = Purchase.query.get_or_404(id)
    db.session.delete(purchase)
    db.session.commit()
    log_action('delete_purchase', f'Удалена поставка #{purchase.id}')
    flash('Поставка удалена', 'success')
    return redirect(url_for('purchases.list_purchases'))