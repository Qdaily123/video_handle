# -*- mode: python ; coding: utf-8 -*-
"""
视频处理工具 - PyInstaller 打包配置
"""

import sys
import os

block_cipher = None

# 获取项目根目录
ROOT_DIR = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['main.py'],  # 入口文件
    pathex=[ROOT_DIR],
    binaries=[],
    datas=[
        # 如果有资源文件，在这里添加
        # ('resources/icons', 'resources/icons'),
    ],
    hiddenimports=[
        'PyQt6',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'PIL',
        'PIL.Image',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除不需要的模块以减小体积
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'IPython',
        'jupyter',
        'notebook',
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
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='视频处理工具',  # 生成的 exe 名称
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # 使用 UPX 压缩（如果可用）
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # False = 无控制台窗口（GUI程序）
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # 如果有图标文件，取消下面的注释并指定路径
    # icon='resources/icons/app.ico',
)

