# @Manifest: [Auto-Update req: true] -> 字体管理器和自动下载
# @IO: IN={字体family/weight/italic参数, Google Fonts API} OUT={字体文件路径, PIL.ImageFont对象, get_font(), download_font()}
# @Role: [Manager] 管理字体资源、自动下载缺失字体、提供统一的字体访问接口（支持并发下载）

import os
import ssl
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, Dict, Tuple, List
from pathlib import Path
from PIL import ImageFont

from .font_loader import FontLoader
from ..utils.paths import get_fonts_dir, is_frozen


class FontManager:
    """
    字体管理器

    负责管理项目中的字体资源，包括：
    1. 解析字体family/weight/italic到文件名的映射
    2. 检查本地字体文件是否存在
    3. 自动从Google Fonts下载缺失的字体
    4. 提供统一的字体加载接口
    """

    # 字体weight到文件名后缀的映射
    WEIGHT_MAPPING = {
        100: 'Thin',
        200: 'ExtraLight',
        300: 'Light',
        400: 'Regular',
        500: 'Medium',
        600: 'SemiBold',
        700: 'Bold',
        800: 'ExtraBold',
        900: 'Black',
    }

    # Google Fonts GitHub raw content URL模板
    # 使用GitHub仓库直接访问字体文件
    GITHUB_FONTS_BASE_URL = "https://github.com/google/fonts/raw/main/ofl/{family_lower}/{filename}"

    def __init__(self, fonts_dir: Optional[str] = None):
        """
        初始化字体管理器

        Args:
            fonts_dir: 字体文件存储的根目录。如果为None，则使用默认路径。
                       在开发环境中为 remix/fonts，打包后为嵌入的fonts目录。
        """
        if fonts_dir is None:
            fonts_dir = get_fonts_dir()
        self.fonts_dir = Path(fonts_dir)
        self.font_loader = FontLoader()
        self._is_frozen = is_frozen()

        # 确保fonts目录存在（仅在开发环境中创建，打包后目录是只读的）
        if not self._is_frozen:
            self.fonts_dir.mkdir(parents=True, exist_ok=True)

    def get_font_path(
        self,
        family: str = "Montserrat",
        weight: int = 900,
        italic: bool = True,
        auto_download: bool = True
    ) -> str:
        """
        获取字体文件路径

        如果字体不存在且auto_download=True，则自动下载。

        Args:
            family: 字体家族名称（如 "Montserrat"）
            weight: 字体粗细（100-900）
            italic: 是否为斜体
            auto_download: 字体不存在时是否自动下载

        Returns:
            字体文件的绝对路径

        Raises:
            FileNotFoundError: 字体文件不存在且未自动下载
            ValueError: 不支持的weight值
        """
        # 构建字体文件路径
        font_filename = self._build_font_filename(family, weight, italic)
        font_path = self.fonts_dir / family / font_filename

        # 检查字体是否存在
        if font_path.exists():
            return str(font_path)

        # 如果不存在且允许自动下载（打包环境中禁用自动下载）
        if auto_download and not self._is_frozen:
            print(f"字体 {font_filename} 不存在，正在从Google Fonts下载...")
            self.download_font_family(family)

            # 再次检查字体是否存在
            if font_path.exists():
                print(f"✓ 字体下载成功: {font_path}")
                return str(font_path)
            else:
                raise FileNotFoundError(
                    f"字体下载后仍未找到文件: {font_path}\n"
                    f"可能该字体不包含 weight={weight}, italic={italic} 的变体"
                )

        raise FileNotFoundError(
            f"字体文件不存在: {font_path}\n"
            f"请手动下载或设置 auto_download=True"
        )

    def get_font(
        self,
        family: str = "Montserrat",
        weight: int = 900,
        italic: bool = True,
        size: int = 60,
        auto_download: bool = True
    ) -> ImageFont.FreeTypeFont:
        """
        获取字体对象

        Args:
            family: 字体家族名称
            weight: 字体粗细（100-900）
            italic: 是否为斜体
            size: 字体大小
            auto_download: 字体不存在时是否自动下载

        Returns:
            PIL ImageFont对象
        """
        font_path = self.get_font_path(family, weight, italic, auto_download)
        return self.font_loader.load_font(font_path, size)

    def download_font_family(self, family: str) -> bool:
        """
        从Google Fonts GitHub下载完整的字体家族

        Args:
            family: 字体家族名称（如 "Montserrat"）

        Returns:
            True if successful, False otherwise
        """
        print(f"正在从Google Fonts GitHub下载 {family}...")

        family_lower = family.lower()
        family_dir = self.fonts_dir / family
        family_dir.mkdir(parents=True, exist_ok=True)

        # 创建SSL context
        ssl_context = ssl._create_unverified_context()

        # 定义要下载的字体变体列表
        # 对于Montserrat，我们下载所有主要变体
        variants = []
        for weight, weight_name in self.WEIGHT_MAPPING.items():
            # 普通样式
            if weight == 400:
                variants.append(f"{family}-Regular.ttf")
            else:
                variants.append(f"{family}-{weight_name}.ttf")
            # 斜体样式
            variants.append(f"{family}-{weight_name}Italic.ttf")

        downloaded_count = 0
        failed_count = 0

        def download_single_font(filename: str) -> Tuple[bool, str, Optional[str]]:
            """下载单个字体文件（用于并发执行）"""
            try:
                url = self.GITHUB_FONTS_BASE_URL.format(
                    family_lower=family_lower,
                    filename=filename
                )

                with urllib.request.urlopen(url, timeout=30, context=ssl_context) as response:
                    font_data = response.read()

                target_path = family_dir / filename
                with open(target_path, 'wb') as f:
                    f.write(font_data)

                return True, filename, None

            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return False, filename, None  # 变体不存在，不视为错误
                return False, filename, f"HTTP {e.code}"
            except Exception as e:
                return False, filename, str(e)

        # 使用线程池并发下载（最多4个并发）
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(download_single_font, f): f for f in variants}

            for future in as_completed(futures):
                success, filename, error = future.result()
                if success:
                    downloaded_count += 1
                    print(f"  ✓ 下载: {filename}")
                elif error:
                    failed_count += 1
                    print(f"  ✗ 下载失败 {filename}: {error}")

        if downloaded_count > 0:
            print(f"✓ 成功下载 {family}，共 {downloaded_count} 个字体文件")
            if failed_count > 0:
                print(f"  {failed_count} 个变体不可用")
            return True
        else:
            print(f"✗ 未能下载任何 {family} 字体文件")
            return False

    def _build_font_filename(self, family: str, weight: int, italic: bool) -> str:
        """
        根据参数构建字体文件名

        Args:
            family: 字体家族名称
            weight: 字体粗细
            italic: 是否为斜体

        Returns:
            字体文件名（如 "Montserrat-BlackItalic.ttf"）

        Raises:
            ValueError: 不支持的weight值
        """
        if weight not in self.WEIGHT_MAPPING:
            raise ValueError(
                f"不支持的weight值: {weight}\n"
                f"支持的值: {list(self.WEIGHT_MAPPING.keys())}"
            )

        weight_name = self.WEIGHT_MAPPING[weight]
        italic_suffix = "Italic" if italic else ""

        # 特殊处理Regular的命名
        if weight == 400 and not italic:
            filename = f"{family}-Regular.ttf"
        else:
            filename = f"{family}-{weight_name}{italic_suffix}.ttf"

        return filename

    def list_installed_fonts(self, family: Optional[str] = None) -> list:
        """
        列出已安装的字体文件

        Args:
            family: 可选，只列出指定家族的字体

        Returns:
            字体文件路径列表
        """
        if family:
            family_dir = self.fonts_dir / family
            if not family_dir.exists():
                return []
            return [str(p) for p in family_dir.glob("*.ttf")]
        else:
            return [str(p) for p in self.fonts_dir.rglob("*.ttf")]

    def clear_cache(self):
        """清空字体加载器的缓存"""
        self.font_loader.clear_cache()


# 便捷函数
def get_font(
    family: str = "Montserrat",
    weight: int = 900,
    italic: bool = True,
    size: int = 60,
    fonts_dir: Optional[str] = None
) -> ImageFont.FreeTypeFont:
    """
    便捷函数：获取字体对象

    Args:
        family: 字体家族名称
        weight: 字体粗细（100-900）
        italic: 是否为斜体
        size: 字体大小
        fonts_dir: 字体目录（可选，默认自动检测）

    Returns:
        PIL ImageFont对象
    """
    manager = FontManager(fonts_dir)
    return manager.get_font(family, weight, italic, size)
