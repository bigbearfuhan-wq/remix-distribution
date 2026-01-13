# -*- mode: python ; coding: utf-8 -*-
# @Manifest: [Auto-Update req: true] -> PyInstaller打包配置文件
# @IO: IN={Python源码, 资源文件} OUT={独立可执行文件}
# @Role: [Config] 定义PyInstaller打包选项和资源嵌入规则

"""
Remix - Kinetic Typography Subtitle Compositor
PyInstaller Spec File

此文件定义了如何将Python项目打包为独立的可执行文件。
支持 macOS, Windows, Linux 三平台。

使用方法:
    pyinstaller remix.spec

或通过构建脚本:
    ./scripts/build.sh    # macOS/Linux
    scripts/build.ps1     # Windows
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# 获取项目根目录
SPEC_ROOT = os.path.dirname(os.path.abspath(SPEC))
# remix源码目录（已集成到本项目根目录）
REMIX_ROOT = SPEC_ROOT

# 平台检测
IS_WINDOWS = sys.platform == 'win32'
IS_MACOS = sys.platform == 'darwin'
IS_LINUX = sys.platform.startswith('linux')

# 可执行文件名称
if IS_WINDOWS:
    EXE_NAME = 'remix.exe'
else:
    EXE_NAME = 'remix'

# 收集数据文件
# fonts目录包含字体资源
datas = [
    (os.path.join(REMIX_ROOT, 'fonts'), 'fonts'),  # 嵌入字体资源
]

# 隐藏导入 - PyInstaller可能无法自动检测的模块
hiddenimports = [
    # OpenCV相关
    'cv2',
    # NumPy相关
    'numpy',
    'numpy.core._methods',
    'numpy.lib.format',
    # Pillow相关
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    'PIL.ImageFont',
    # 项目模块
    'src',
    'src.parser',
    'src.parser.srt_parser',
    'src.parser.word_tokenizer',
    'src.physics',
    'src.physics.spring_damper',
    'src.physics.animation_curve',
    'src.renderer',
    'src.renderer.frame_buffer',
    'src.renderer.text_renderer',
    'src.compositor',
    'src.compositor.video_compositor',
    'src.fonts',
    'src.fonts.font_loader',
    'src.fonts.font_manager',
    'src.utils',
    'src.utils.paths',
    # 硬件加速模块
    'src.hardware',
    'src.hardware.capabilities',
    'src.hardware.detector',
    'src.hardware.encoders',
    'src.hardware.gpu_accelerator',
    'config',
    # GPU加速（可选，CuPy相关）
    'cupy',
    'cupyx',
    'cupyx.scipy',
    'cupyx.scipy.ndimage',
]

# 排除不需要的模块（减小体积）
excludes = [
    'tkinter',
    'matplotlib',
    'scipy',
    'pandas',
    'IPython',
    'jupyter',
    'notebook',
    'pytest',
    'sphinx',
    'setuptools',
    'wheel',
    'pip',
]

# 分析阶段
a = Analysis(
    [os.path.join(REMIX_ROOT, 'main.py')],
    pathex=[REMIX_ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# 打包Python字节码
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=None,
)

# 创建可执行文件
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=EXE_NAME.replace('.exe', ''),  # 移除.exe后缀，PyInstaller会自动添加
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,  # 保留符号表以便调试
    upx=True,     # 使用UPX压缩（如果可用）
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # 保留控制台窗口（CLI工具）
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # macOS特定选项
    icon=None,  # 可以设置为 'assets/icon.icns'
)

# macOS应用程序包（可选，用于创建.app）
# 如果需要创建macOS .app包，取消下面的注释
# app = BUNDLE(
#     exe,
#     name='Remix.app',
#     icon='assets/icon.icns',
#     bundle_identifier='com.remix.kinetic-typography',
#     info_plist={
#         'NSHighResolutionCapable': 'True',
#         'CFBundleShortVersionString': '1.0.0',
#     },
# )
