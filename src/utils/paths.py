# @Manifest: [Auto-Update req: true] -> 资源路径工具函数
# @IO: IN={} OUT={str, get_base_path(), get_fonts_dir()}
# @Role: [Utility] 提供PyInstaller打包兼容的资源路径获取函数

"""
资源路径工具模块

支持两种运行环境：
1. 开发环境：直接使用项目目录结构
2. 打包环境：使用PyInstaller的_MEIPASS临时目录

PyInstaller打包后，所有嵌入的资源文件会被解压到sys._MEIPASS指向的临时目录。
此模块提供统一的接口来获取资源路径，使代码在两种环境下都能正常工作。
"""

import sys
import os
from typing import Optional


def is_frozen() -> bool:
    """
    检查是否在PyInstaller打包环境中运行

    Returns:
        True if running from PyInstaller bundle, False otherwise
    """
    return getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')


def get_base_path() -> str:
    """
    获取基础路径（支持PyInstaller打包）

    在开发环境中返回项目根目录（remix/）。
    在打包环境中返回PyInstaller的_MEIPASS临时目录。

    Returns:
        str: 基础路径的绝对路径

    Example:
        >>> base = get_base_path()
        >>> # 开发环境: /path/to/remix
        >>> # 打包环境: /var/folders/.../remix (临时目录)
    """
    if is_frozen():
        # PyInstaller打包后，资源在 _MEIPASS 目录
        return sys._MEIPASS
    else:
        # 开发环境，使用项目根目录
        # 当前文件: remix/src/utils/paths.py
        # 项目根目录: remix/
        current_file = os.path.abspath(__file__)
        utils_dir = os.path.dirname(current_file)      # remix/src/utils
        src_dir = os.path.dirname(utils_dir)           # remix/src
        project_root = os.path.dirname(src_dir)        # remix
        return project_root


def get_fonts_dir() -> str:
    """
    获取字体资源目录路径

    Returns:
        str: 字体目录的绝对路径

    Example:
        >>> fonts = get_fonts_dir()
        >>> # 开发环境: /path/to/remix/fonts
        >>> # 打包环境: /var/folders/.../fonts
    """
    return os.path.join(get_base_path(), 'fonts')


def get_resource_path(relative_path: str) -> str:
    """
    获取任意资源文件的绝对路径

    Args:
        relative_path: 相对于项目根目录的路径

    Returns:
        str: 资源文件的绝对路径

    Example:
        >>> path = get_resource_path('fonts/Montserrat/Montserrat-Black.ttf')
        >>> os.path.exists(path)  # True (如果文件存在)
    """
    return os.path.join(get_base_path(), relative_path)


def ensure_output_dir(output_path: str) -> str:
    """
    确保输出目录存在

    Args:
        output_path: 输出文件的路径

    Returns:
        str: 输出目录的绝对路径
    """
    output_dir = os.path.dirname(os.path.abspath(output_path))
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    return output_dir
