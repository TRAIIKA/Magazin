from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from web.database import db
from web.models import SupportMessage

bp = Blueprint('support', __name__, url_prefix='/support')

@bp.route('/send', methods=['POST'])
def send_message():
    try:
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        user_id = current_user.id if current_user.is_authenticated else None

        if not name or not email or not message:
            return jsonify({'success': False, 'error': 'Заполните все поля'}), 400

        msg = SupportMessage(
            user_id=user_id,
            name=name,
            email=email,
            message=message,
            status='new'
        )
        db.session.add(msg)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Сообщение отправлено. Мы ответим вам в ближайшее время.'})
    except Exception as e:
        print(f"Ошибка: {e}")
        return jsonify({'success': False, 'error': 'Ошибка сервера'}), 500

@bp.route('/my_messages')
@login_required
def my_messages():
    """Личный кабинет пользователя: список его обращений в поддержку"""
    messages = SupportMessage.query.filter_by(user_id=current_user.id).order_by(SupportMessage.created_at.desc()).all()
    return render_template('support/my_messages.html', messages=messages)