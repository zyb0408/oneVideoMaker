# -*- mode: python ; coding: utf-8 -*-
# OneWordVideoMaker PyInstaller 配置文件 (Mac 专用)

import os
from pathlib import Path

block_cipher = None

# Mac 专用数据文件配置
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

# Mac 专用隐藏导入
hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtWidgets', 
    'PySide6.QtGui',
    'PySide6.QtMultimedia',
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
    'Foundation',
    'AppKit',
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
        'win32api',
        'win32con',
        'win32gui',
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
    debug=False,  # 关闭调试模式
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Mac 上禁用 UPX
    console=False,  # 关闭控制台，正常GUI模式
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='OneWordVideoMaker',
)

# macOS App Bundle
app = BUNDLE(
    coll,
    name='OneWordVideoMaker.app',
    icon=None,
    bundle_identifier='com.onewordvideomaker.app',
    info_plist={
        'CFBundleShortVersionString': '1.0.0',
        'CFBundleVersion': '1.0.0',
        'CFBundleDisplayName': '一键视频生成器',
        'CFBundleExecutable': 'OneWordVideoMaker',
        'CFBundleIdentifier': 'com.onewordvideomaker.app',
        'CFBundleInfoDictionaryVersion': '6.0',
        'CFBundleName': 'OneWordVideoMaker',
        'CFBundlePackageType': 'APPL',
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '10.13.0',
        'NSHumanReadableCopyright': 'Copyright © 2024 OneWordVideoMaker',
    },
)
