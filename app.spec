# app.spec
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import os
from PyInstaller.utils.hooks import collect_submodules

# Собираем скрытые импорты для динамических модулей
hiddenimports = []
hiddenimports += collect_submodules('pptx')
hiddenimports += collect_submodules('PIL')
hiddenimports += collect_submodules('waitress')

# Определяем файлы данных для включения
datas = [
    ('templates', 'templates'),
    ('static', 'static'),
    ('config.ini', '.'),  # Убедитесь, что 'config.ini' находится в том же каталоге, что и ваш 'app.spec'
    ('PPtemplates', 'PPtemplates'),
    ('Данные для презентации', 'Данные для презентации'),
]

a = Analysis(['app.py'],
             pathex=[],
             binaries=[],
             datas=datas,
             hiddenimports=hiddenimports,
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)

pyz = PYZ(a.pure, a.zipped_data,
          cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name='Создание презентации',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon='baltika.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='app'
)
