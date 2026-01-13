# @Manifest: [Auto-Update req: true] -> 单词文字渲染器
# @IO: IN={单词文本, 缩放值, 字体参数, FontManager, FontConfig, GPUAccelerator} OUT={RGBA图像, TextRenderer类}
# @Role: [Renderer] 使用Pillow渲染单个单词，支持中心锚点缩放变换，集成字体管理和GPU加速

from PIL import Image, ImageDraw, ImageFont
import numpy as np
import sys
import os
from typing import Tuple, Optional

# 导入字体管理模块（如果可用）
try:
    # 添加项目根目录到路径
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, project_root)
    from src.fonts import FontManager
    from config import FontConfig
    FONTS_AVAILABLE = True
except ImportError:
    FONTS_AVAILABLE = False
    FontManager = None
    FontConfig = None


class TextRenderer:
    """
    文字渲染器

    功能：
        1. 渲染单个单词到RGBA图像
        2. 支持中心锚点缩放变换
        3. 支持字体、颜色、描边等样式
    """

    def __init__(
        self,
        font_size: int = 60,
        font_color: Tuple[int, int, int, int] = (255, 255, 255, 255),
        font_family: str = "Arial",
        stroke_width: int = 2,
        stroke_color: Tuple[int, int, int, int] = (0, 0, 0, 255),
        canvas_size: Tuple[int, int] = (1080, 1920),
        # 新增：字体管理参数
        font_manager: Optional['FontManager'] = None,
        font_config: Optional['FontConfig'] = None,
        font_weight: int = 900,
        font_italic: bool = False,
        font_auto_download: bool = True,
        # GPU加速参数
        gpu_accelerator: Optional[object] = None
    ):
        """
        初始化文字渲染器

        Args:
            font_size: 字体大小
            font_color: 字体颜色 (RGBA)
            font_family: 字体名称（如果使用FontManager则为字体家族名）
            stroke_width: 描边宽度
            stroke_color: 描边颜色 (RGBA)
            canvas_size: 画布尺寸 (width, height)
            font_manager: 可选，FontManager实例（启用高级字体管理）
            font_config: 可选，FontConfig实例（如果提供则使用其参数）
            font_weight: 字体粗细 (100-900)
            font_italic: 是否为斜体
            font_auto_download: 是否自动下载缺失的字体
            gpu_accelerator: 可选，GPUAccelerator实例（启用GPU加速缩放）
        """
        self.stroke_width = stroke_width
        self.stroke_color = stroke_color
        self.canvas_size = canvas_size
        self.font_manager = font_manager
        self.gpu_accelerator = gpu_accelerator

        # 如果提供了FontConfig，从中获取参数
        if font_config is not None:
            self.font_size = font_config.size
            self.font_color = font_config.color
            self.font_family = font_config.family
            self.font_weight = font_config.weight
            self.font_italic = font_config.italic
            self.font_auto_download = font_config.auto_download
        else:
            self.font_size = font_size
            self.font_color = font_color
            self.font_family = font_family
            self.font_weight = font_weight
            self.font_italic = font_italic
            self.font_auto_download = font_auto_download

        # 加载字体
        self.font = self._load_font()

    def _load_font(self) -> ImageFont.FreeTypeFont:
        """
        加载字体

        使用FontManager（如果可用）或回退到传统方法。

        Returns:
            ImageFont对象
        """
        # 方法1: 使用FontManager（推荐）
        if self.font_manager is not None and FONTS_AVAILABLE:
            try:
                font = self.font_manager.get_font(
                    family=self.font_family,
                    weight=self.font_weight,
                    italic=self.font_italic,
                    size=self.font_size,
                    auto_download=self.font_auto_download
                )
                print(f"✓ 已加载字体: {self.font_family} (weight={self.font_weight}, italic={self.font_italic})")
                return font
            except Exception as e:
                print(f"Warning: FontManager加载失败: {e}")
                print(f"         回退到传统字体加载方式")

        # 方法2: 传统方式（兼容旧代码）
        try:
            font = ImageFont.truetype(self.font_family, self.font_size)
            return font
        except OSError:
            # 回退到系统字体（支持字号设置）
            print(f"Warning: 字体 '{self.font_family}' 未找到，尝试系统字体...")
            return self._load_fallback_font()

    def _load_fallback_font(self) -> ImageFont.FreeTypeFont:
        """
        加载回退字体

        按优先级尝试常见系统字体，确保返回的字体支持字号设置。
        """
        # 跨平台系统字体列表
        fallback_fonts = [
            # macOS
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
            # Windows
            "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\segoeui.ttf",
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]

        for fallback in fallback_fonts:
            try:
                font = ImageFont.truetype(fallback, self.font_size)
                print(f"  ✓ 使用回退字体: {fallback} (size={self.font_size})")
                return font
            except (OSError, IOError):
                continue

        # 最后手段：使用Pillow内置的默认字体
        # 注意：这个字体不支持字号设置，字幕会非常小
        print(f"ERROR: 无法加载任何系统字体，字幕将显示异常小！")
        print(f"       请确保系统安装了 Arial 或 DejaVu Sans 字体")
        return ImageFont.load_default()

    def get_text_bbox(self, text: str) -> Tuple[int, int, int, int]:
        """
        获取文字的边界框

        Args:
            text: 文本内容

        Returns:
            Tuple[int, int, int, int]: (left, top, right, bottom)
        """
        # 创建临时图像用于测量
        temp_img = Image.new('RGBA', (1, 1), (0, 0, 0, 0))
        draw = ImageDraw.Draw(temp_img)

        # 使用 textbbox 获取边界框（相对于原点）
        bbox = draw.textbbox((0, 0), text, font=self.font, stroke_width=self.stroke_width)

        return bbox

    def render_word(
        self,
        word: str,
        scale: float,
        position: Tuple[int, int],
        opacity: float = 1.0
    ) -> Image.Image:
        """
        渲染单个单词

        Args:
            word: 单词文本
            scale: 缩放比例
            position: 位置 (x, y) - 文字中心点坐标
            opacity: 不透明度 (0.0 - 1.0)

        Returns:
            Image.Image: RGBA图像

        Algorithm:
            1. 计算原始文字尺寸
            2. 渲染到临时画布
            3. 应用中心锚点缩放变换：
               - 计算几何中心
               - 先缩放，再平移到目标位置
            4. 应用不透明度
        """
        if scale <= 0.0:
            # 缩放为0时返回空图像
            return Image.new('RGBA', self.canvas_size, (0, 0, 0, 0))

        # 获取文字边界框
        bbox = self.get_text_bbox(word)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # 计算缩放后的尺寸
        scaled_width = int(text_width * scale)
        scaled_height = int(text_height * scale)

        # 创建临时画布（原始尺寸）
        temp_canvas = Image.new('RGBA', (text_width + 20, text_height + 20), (0, 0, 0, 0))
        draw = ImageDraw.Draw(temp_canvas)

        # 渲染文字到临时画布中心
        text_x = 10 - bbox[0]
        text_y = 10 - bbox[1]

        draw.text(
            (text_x, text_y),
            word,
            font=self.font,
            fill=self.font_color,
            stroke_width=self.stroke_width,
            stroke_fill=self.stroke_color
        )

        # 应用缩放（使用高质量重采样，支持GPU加速）
        if scale != 1.0:
            new_size = (scaled_width + 20, scaled_height + 20)
            if self.gpu_accelerator is not None:
                temp_canvas = self.gpu_accelerator.resize_lanczos(temp_canvas, new_size)
            else:
                temp_canvas = temp_canvas.resize(new_size, Image.Resampling.LANCZOS)

        # 应用不透明度
        if opacity < 1.0:
            alpha = temp_canvas.split()[3]
            alpha = alpha.point(lambda p: int(p * opacity))
            temp_canvas.putalpha(alpha)

        # 创建最终画布
        final_canvas = Image.new('RGBA', self.canvas_size, (0, 0, 0, 0))

        # 计算粘贴位置（使缩放后的文字中心对齐到目标位置）
        paste_x = position[0] - (scaled_width + 20) // 2
        paste_y = position[1] - (scaled_height + 20) // 2

        # 粘贴到最终画布
        final_canvas.paste(temp_canvas, (paste_x, paste_y), temp_canvas)

        return final_canvas

    def render_word_simple(
        self,
        word: str,
        scale: float = 1.0
    ) -> Tuple[Image.Image, Tuple[int, int]]:
        """
        简化版渲染（不指定位置，返回最小边界框）

        Args:
            word: 单词文本
            scale: 缩放比例

        Returns:
            Tuple[Image.Image, Tuple[int, int]]: (图像, (width, height))
        """
        if scale <= 0.0:
            return Image.new('RGBA', (1, 1), (0, 0, 0, 0)), (0, 0)

        # 获取文字边界框
        bbox = self.get_text_bbox(word)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # 计算缩放后的尺寸
        scaled_width = int(text_width * scale) + 20
        scaled_height = int(text_height * scale) + 20

        # 创建画布
        canvas = Image.new('RGBA', (text_width + 20, text_height + 20), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # 渲染文字
        text_x = 10 - bbox[0]
        text_y = 10 - bbox[1]

        draw.text(
            (text_x, text_y),
            word,
            font=self.font,
            fill=self.font_color,
            stroke_width=self.stroke_width,
            stroke_fill=self.stroke_color
        )

        # 应用缩放（支持GPU加速）
        if scale != 1.0:
            new_size = (scaled_width, scaled_height)
            if self.gpu_accelerator is not None:
                canvas = self.gpu_accelerator.resize_lanczos(canvas, new_size)
            else:
                canvas = canvas.resize(new_size, Image.Resampling.LANCZOS)

        return canvas, (scaled_width, scaled_height)


if __name__ == "__main__":
    # 测试代码
    renderer = TextRenderer(
        font_size=80,
        font_color=(255, 255, 255, 255),
        stroke_width=3,
        stroke_color=(0, 0, 0, 255)
    )

    # 测试不同缩放比例
    test_scales = [0.5, 0.8, 1.0, 1.2, 1.5]
    center_pos = (540, 960)  # 屏幕中心

    for scale in test_scales:
        img = renderer.render_word("Spring", scale, center_pos)
        img.save(f"test_word_scale_{scale:.1f}.png")
        print(f"Rendered 'Spring' at scale {scale:.1f}")

    print("Test images saved!")
