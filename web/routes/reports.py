from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from web.models import Sale, SaleItem, Product
from sqlalchemy import func
from datetime import datetime, timedelta
from web.database import db

bp = Blueprint('reports', __name__, url_prefix='/reports')

@bp.route('/')
@login_required
def index():
    if not current_user.is_manager():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    return render_template('reports/index.html')

@bp.route('/sales_by_period')
@login_required
def sales_by_period():
    if not current_user.is_manager():
        return redirect(url_for('index'))
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    if start_date and end_date:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        sales = Sale.query.filter(Sale.date >= start, Sale.date < end).all()
        total_revenue = sum(s.total for s in sales)
    else:
        sales = []
        total_revenue = 0
    return render_template('reports/index.html', sales=sales, total_revenue=total_revenue, start_date=start_date, end_date=end_date)

@bp.route('/top_products')
@login_required
def top_products():
    if not current_user.is_manager():
        return redirect(url_for('index'))
    top = db.session.query(Product.name, func.sum(SaleItem.quantity).label('total_sold')) \
        .join(SaleItem, Product.id == SaleItem.product_id) \
        .group_by(Product.id) \
        .order_by(func.sum(SaleItem.quantity).desc()) \
        .limit(10).all()
    return render_template('reports/index.html', top_products=top)