from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from web.models import AuditLog

bp = Blueprint('audit', __name__, url_prefix='/audit')

@bp.route('/logs')
@login_required
def view_logs():
    if not current_user.is_admin():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('index'))
    page = request.args.get('page', 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).paginate(page=page, per_page=50)
    return render_template('audit/logs.html', logs=logs)