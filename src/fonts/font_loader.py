# @Manifest: [Auto-Update req: true] -> 字体文件加载器
# @IO: IN={字体文件路径, 字体大小} OUT={PIL.ImageFont对象, load_font()}
# @Role: [Loader] 从本地文件系统加载TTF/OTF字体文件并创建ImageFont对象

import os
from typing import Optional, Dict, Tuple
from PIL import ImageFont, Image


class FontLoader:
    """
    字体文件加载器

    负责从本地文件系统加载字体文件，支持TTF和OTF格式。
    提供字体缓存机制，避免重复加载同一字体文件。
    """

    def __init__(self):
        """初始化字体加载器"""
        # 字体缓存: (font_path, size) -> ImageFont对象
        self._font_cache: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}

    def load_font(
        self,
        font_path: str,
        size: int = 60,
        use_cache: bool = True
    ) -> ImageFont.FreeTypeFont:
        """
        从本地文件系统加载字体

        Args:
            font_path: 字体文件的绝对路径或相对路径
            size: 字体大小（像素）
            use_cache: 是否使用缓存

        Returns:
            PIL ImageFont对象

        Raises:
            FileNotFoundError: 字体文件不存在
            OSError: 字体文件损坏或不支持
        """
        # 检查缓存
        cache_key = (font_path, size)
        if use_cache and cache_key in self._font_cache:
            return self._font_cache[cache_key]

        # 验证文件存在
        if not os.path.exists(font_path):
            raise FileNotFoundError(f"字体文件不存在: {font_path}")

        # 验证文件扩展名
        ext = os.path.splitext(font_path)[1].lower()
        if ext not in ['.ttf', '.otf']:
            raise ValueError(f"不支持的字体格式: {ext}，仅支持 .ttf 和 .otf")

        # 加载字体
        try:
            font = ImageFont.truetype(font_path, size)
        except OSError as e:
            raise OSError(f"无法加载字体文件 {font_path}: {e}")

        # 缓存字体对象
        if use_cache:
            self._font_cache[cache_key] = font

        return font

    def clear_cache(self):
        """清空字体缓存"""
        self._font_cache.clear()

    def get_cache_size(self) -> int:
        """获取缓存中的字体数量"""
        return len(self._font_cache)

    @staticmethod
    def validate_font_file(font_path: str) -> bool:
        """
        验证字体文件是否有效

        Args:
            font_path: 字体文件路径

        Returns:
            True if valid, False otherwise
        """
        if not os.path.exists(font_path):
            return False

        ext = os.path.splitext(font_path)[1].lower()
        if ext not in ['.ttf', '.otf']:
            return False

        # 尝试加载测试
        try:
            ImageFont.truetype(font_path, 10)
            return True
        except Exception:
            return False


def load_font(font_path: str, size: int = 60) -> ImageFont.FreeTypeFont:
    """
    便捷函数：加载字体文件

    Args:
        font_path: 字体文件路径
        size: 字体大小

    Returns:
        PIL ImageFont对象
    """
    loader = FontLoader()
    return loader.load_font(font_path, size)
