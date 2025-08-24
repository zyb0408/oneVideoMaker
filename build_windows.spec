# -*- mode: python ; coding: utf-8 -*-
# OneWordVideoMaker PyInstaller 配置文件 (Windows 专用)

import os

block_cipher = None

# Windows 专用数据文件配置
datas = [
    ('src', 'src'),
]

# 检查并添加配置文件
if os.path.exists('config.yaml'):
    datas.append(('config.yaml', '.'))

# 检查字体目录是否存在
if os.path.exists('fonts'):
    datas.append(('fonts', 'fonts'))

# 检查数据目录
if os.path.exists('data'):
    datas.append(('data', 'data'))

# Windows 专用隐藏导入
hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtWidgets', 
    'PySide6.QtGui',
    'PySide6.QtMultimedia',
    'PySide6.QtWinExtras',
    'edge_tts',
    'gtts',
    'moviepy.editor',
    'moviepy.video.io.VideoFileClip',
    'moviepy.audio.io.AudioFileClip',
    'ffmpeg',
    'pydub',
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    'PIL.ImageFont',
    'yaml',
    'requests',
    'aiohttp',
    'asyncio',
    'win32api',
    'win32con',
    'win32gui',
    'winsound',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'numpy',
        'scipy',
        'pandas',
        'jupyter',
        'IPython',
        'Foundation',
        'AppKit',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='OneWordVideoMaker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加 .ico 文件路径
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='OneWordVideoMaker',
)