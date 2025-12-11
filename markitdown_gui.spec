# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import sys
from pathlib import Path

# magikaの全データファイルを含める
magika_path = Path(sys.executable).parent / 'Lib' / 'site-packages' / 'magika'
if not magika_path.exists():
    # 開発環境の場合
    import magika
    import os
    magika_path = Path(os.path.dirname(magika.__file__))

a = Analysis(
    ['app_gui.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('.env.example', '.'),
        (str(magika_path), 'magika'),  # magika全体を含める
    ],
    hiddenimports=[
        'azure.ai.documentintelligence',
        'azure.ai.documentintelligence.models',
        'azure.core.credentials',
        'markitdown',
        'dotenv',
        'pandas',
        'openpyxl',
        'pdfminer',
        'pdfminer.six',
        'mammoth',
        'python_pptx',
        'beautifulsoup4',
        'lxml',
        'markdownify',
        'magika',
        'tkinter',
        'onnxruntime',
        'fitz',
        'PIL',
        'PIL.Image',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='markitdown-gui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # GUIモードなのでコンソール非表示
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
