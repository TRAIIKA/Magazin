from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from web.database import db
from web.models import Sale, Product, SaleItem
from sqlalchemy import func, extract
from datetime import datetime, timedelta

bp = Blueprint('analytics', __name__, url_prefix='/analytics')

@bp.route('/dashboard')
@login_required
def dashboard():
    # Общая выручка
    total_revenue = db.session.query(func.sum(Sale.total)).scalar() or 0
    # Количество продаж
    total_sales = Sale.query.count()
    # Средний чек
    avg_check = total_revenue / total_sales if total_sales else 0
    # Топ-5 товаров по количеству
    top_products = db.session.query(
        Product.name, func.sum(SaleItem.quantity).label('total_sold')
    ).join(SaleItem).group_by(Product.id).order_by(func.sum(SaleItem.quantity).desc()).limit(5).all()
    
    return render_template('analytics/dashboard.html',
                           total_revenue=total_revenue,
                           total_sales=total_sales,
                           avg_check=avg_check,
                           top_products=top_products)

@bp.route('/sales_chart')
@login_required
def sales_chart():
    # Данные для графика (последние 7 дней)
    end = datetime.now()
    start = end - timedelta(days=7)
    daily_sales = db.session.query(
        func.date(Sale.date).label('day'),
        func.sum(Sale.total).label('total')
    ).filter(Sale.date >= start, Sale.date <= end).group_by(func.date(Sale.date)).all()
    
    data = {
        'labels': [d.day for d in daily_sales],
        'values': [d.total for d in daily_sales]
    }
    return jsonify(data)