from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from web.database import db
from web.models import Sale, Return, ReturnItem, SaleItem, Product
from web.utils import log_action

bp = Blueprint('returns', __name__, url_prefix='/returns')

@bp.before_request
@login_required
def manager_required():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))

@bp.route('/')
def list_returns():
    returns = Return.query.order_by(Return.date.desc()).all()
    return render_template('returns/list.html', returns=returns)

@bp.route('/new/<int:sale_id>', methods=['GET', 'POST'])
def new_return(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    if request.method == 'POST':
        reason = request.form.get('reason')
        total_refund = 0.0

        return_obj = Return(
            sale_id=sale.id,
            reason=reason,
            total_refund=0.0,
            user_id=current_user.id
        )
        db.session.add(return_obj)
        db.session.commit()

        for item in sale.items:
            quantity_return = int(request.form.get(f'item_{item.id}', 0))
            if quantity_return > 0:
                if quantity_return > item.quantity:
                    flash(f'Количество возврата для {item.product.name} превышает проданное', 'danger')
                    db.session.rollback()
                    return redirect(url_for('returns.new_return', sale_id=sale.id))

                refund_amount = (item.price * quantity_return) - (item.discount * (quantity_return / item.quantity) if item.discount else 0)
                total_refund += refund_amount

                return_item = ReturnItem(
                    return_id=return_obj.id,
                    sale_item_id=item.id,
                    quantity=quantity_return,
                    price=item.price
                )
                db.session.add(return_item)

                product = item.product
                product.stock += quantity_return

        return_obj.total_refund = total_refund
        db.session.commit()
        log_action('new_return', f'Оформлен возврат #{return_obj.id} по продаже #{sale.id}')
        flash('Возврат оформлен', 'success')
        return redirect(url_for('returns.list_returns'))

    return render_template('returns/form.html', sale=sale)

@bp.route('/view/<int:id>')
def view_return(id):
    return_obj = Return.query.get_or_404(id)
    return render_template('returns/show.html', return_obj=return_obj)

@bp.route('/delete/<int:id>')
def delete_return(id):
    if not current_user.is_admin():
        flash('Только администратор может удалять возвраты', 'danger')
        return redirect(url_for('returns.list_returns'))
    return_obj = Return.query.get_or_404(id)
    db.session.delete(return_obj)
    db.session.commit()
    log_action('delete_return', f'Удалён возврат #{return_obj.id}')
    flash('Возврат удалён', 'success')
    return redirect(url_for('returns.list_returns'))