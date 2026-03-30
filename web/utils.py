import os
import sys
import uuid
import qrcode
import base64
from werkzeug.utils import secure_filename
from flask import current_app, request
from io import BytesIO
from web.database import db
from web.models import AuditLog
from flask_login import current_user

def save_uploaded_file(file, folder='uploads'):
    if file and file.filename:
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_name = f"{uuid.uuid4().hex}{ext}"

        # Определяем папку для сохранения
        if getattr(sys, 'frozen', False):
            # Запущено из exe — сохраняем рядом с exe в static/uploads
            base_dir = os.path.dirname(sys.executable)
            upload_dir = os.path.join(base_dir, 'static', folder)
        else:
            # Обычный запуск — сохраняем в web/static/uploads
            upload_dir = os.path.join(current_app.root_path, 'web', 'static', folder)

        os.makedirs(upload_dir, exist_ok=True)
        file.save(os.path.join(upload_dir, unique_name))

        # Возвращаем относительный путь (относительно папки static)
        return f"{folder}/{unique_name}"
    return None

def generate_qr_code(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

def log_action(action, details=None):
    """Записывает действие пользователя в лог."""
    try:
        log = AuditLog(
            user_id=current_user.id if current_user.is_authenticated else None,
            action=action,
            details=details,
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f"Failed to write audit log: {e}")