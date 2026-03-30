from flask import Blueprint, render_template
from flask_login import login_required, current_user
from web.models import SupportMessage

bp = Blueprint('profile', __name__, url_prefix='/profile')

@bp.route('/messages')
@login_required
def messages():
    """Страница с обращениями пользователя"""
    messages = SupportMessage.query.filter_by(user_id=current_user.id).order_by(SupportMessage.created_at.desc()).all()
    return render_template('profile/messages.html', messages=messages)