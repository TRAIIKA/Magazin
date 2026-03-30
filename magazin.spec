# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['run_app.py'],                     # главный файл запуска
    pathex=[],
    binaries=[],
    datas=[
        ('web/templates', 'web/templates'),   # все шаблоны
        ('web/static', 'web/static'),         # статические файлы (css, js, изображения)
        ('config.py', '.'),                   # конфигурация
    ],
    hiddenimports=[
        'flask',
        'flask_login',
        'flask_sqlalchemy',
        'werkzeug',
        'qrcode',
        'sqlalchemy',
        'jinja2',
        'markupsafe',
        'web.routes',
        'web.auth',
        'web.models',
        'web.database',
        'web.utils'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Magazin',                     # имя exe
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,                       # True – показывать консольное окно (для отладки)
    icon=None,                          # укажите путь к иконке, если есть
)