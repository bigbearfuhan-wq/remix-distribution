# @Manifest: [Auto-Update req: true] -> 帧缓冲管理器
# @IO: IN={WordToken列表, 缩放值, 位置, GPUAccelerator} OUT={合成帧, FrameBuffer类}
# @Role: [Buffer] 管理每一帧的RGBA图层，支持多单词Alpha混合，集成GPU加速

from PIL import Image
import numpy as np
from typing import List, Tuple, Optional
from .text_renderer import TextRenderer


class FrameBuffer:
    """
    帧缓冲管理器

    功能：
        1. 为每一帧准备RGBA图层
        2. 管理多个单词的叠加渲染
        3. Alpha混合多个文字图层
    """

    def __init__(
        self,
        canvas_size: Tuple[int, int] = (1080, 1920),
        renderer: Optional[TextRenderer] = None,
        gpu_accelerator: Optional[object] = None
    ):
        """
        初始化帧缓冲管理器

        Args:
            canvas_size: 画布尺寸 (width, height)
            renderer: 文字渲染器（可选）
            gpu_accelerator: GPU加速器实例（可选，用于加速Alpha混合）
        """
        self.canvas_size = canvas_size
        self.renderer = renderer or TextRenderer(canvas_size=canvas_size)
        self.gpu_accelerator = gpu_accelerator

        # 当前帧缓冲
        self.buffer: Optional[Image.Image] = None

    def clear(self):
        """清空帧缓冲"""
        self.buffer = Image.new('RGBA', self.canvas_size, (0, 0, 0, 0))

    def add_word(
        self,
        word: str,
        scale: float,
        position: Tuple[int, int],
        opacity: float = 1.0
    ):
        """
        添加单词到当前帧

        Args:
            word: 单词文本
            scale: 缩放比例
            position: 位置 (x, y)
            opacity: 不透明度

        Note:
            如果GPU加速器可用，使用CuPy进行GPU加速Alpha混合
        """
        if self.buffer is None:
            self.clear()

        # 渲染单词
        word_img = self.renderer.render_word(word, scale, position, opacity)

        # Alpha混合到帧缓冲（支持GPU加速）
        if self.gpu_accelerator is not None:
            self.buffer = self.gpu_accelerator.alpha_composite(self.buffer, word_img)
        else:
            self.buffer = Image.alpha_composite(self.buffer, word_img)

    def get_frame(self) -> Image.Image:
        """
        获取当前帧

        Returns:
            Image.Image: RGBA图像
        """
        if self.buffer is None:
            self.clear()

        return self.buffer.copy()

    def get_frame_as_array(self) -> np.ndarray:
        """
        获取当前帧为NumPy数组

        Returns:
            np.ndarray: RGBA数组 (height, width, 4)
        """
        if self.buffer is None:
            self.clear()

        return np.array(self.buffer)

    def composite_words(
        self,
        words_data: List[Tuple[str, float, Tuple[int, int], float]]
    ) -> Image.Image:
        """
        一次性合成多个单词

        Args:
            words_data: 单词数据列表 [(word, scale, position, opacity), ...]

        Returns:
            Image.Image: 合成后的帧

        Example:
            >>> buffer = FrameBuffer()
            >>> words = [("One", 1.0, (540, 800), 1.0), ("Two", 0.8, (540, 1000), 0.8)]
            >>> frame = buffer.composite_words(words)
        """
        self.clear()

        for word, scale, position, opacity in words_data:
            if scale > 0.0:  # 只渲染可见的单词
                self.add_word(word, scale, position, opacity)

        return self.get_frame()


def composite_frame_with_words(
    word_tokens: List[Tuple[str, float, Tuple[int, int]]],
    canvas_size: Tuple[int, int],
    renderer: TextRenderer
) -> Image.Image:
    """
    快捷函数：合成一帧包含多个单词的图像

    Args:
        word_tokens: 单词数据 [(word, scale, position), ...]
        canvas_size: 画布尺寸
        renderer: 文字渲染器

    Returns:
        Image.Image: 合成后的RGBA图像

    Example:
        >>> renderer = TextRenderer()
        >>> tokens = [("Hello", 1.0, (540, 960))]
        >>> frame = composite_frame_with_words(tokens, (1080, 1920), renderer)
    """
    buffer = FrameBuffer(canvas_size, renderer)
    words_data = [(word, scale, pos, 1.0) for word, scale, pos in word_tokens]
    return buffer.composite_words(words_data)


def create_subtitle_layer(
    active_words: List[Tuple[str, float]],
    canvas_size: Tuple[int, int],
    base_y_position: int,
    spacing: int = 20,
    renderer: Optional[TextRenderer] = None
) -> Image.Image:
    """
    创建字幕图层（水平排列多个单词）

    Args:
        active_words: 活跃单词 [(word, scale), ...]
        canvas_size: 画布尺寸
        base_y_position: 基准Y坐标
        spacing: 单词间距
        renderer: 文字渲染器

    Returns:
        Image.Image: 字幕图层

    Note:
        单词水平居中排列
    """
    if not active_words:
        return Image.new('RGBA', canvas_size, (0, 0, 0, 0))

    if renderer is None:
        renderer = TextRenderer(canvas_size=canvas_size)

    buffer = FrameBuffer(canvas_size, renderer)

    # 计算单词总宽度
    total_width = 0
    word_widths = []

    for word, scale in active_words:
        img, (w, h) = renderer.render_word_simple(word, scale)
        word_widths.append(w)
        total_width += w

    # 加上间距
    total_width += spacing * (len(active_words) - 1)

    # 计算起始X坐标（居中）
    start_x = (canvas_size[0] - total_width) // 2
    current_x = start_x

    # 渲染每个单词
    for (word, scale), width in zip(active_words, word_widths):
        position = (current_x + width // 2, base_y_position)
        buffer.add_word(word, scale, position)
        current_x += width + spacing

    return buffer.get_frame()


if __name__ == "__main__":
    # 测试代码
    from .text_renderer import TextRenderer

    # 创建渲染器
    renderer = TextRenderer(
        font_size=70,
        font_color=(255, 255, 255, 255),
        stroke_width=3
    )

    # 创建帧缓冲
    buffer = FrameBuffer(canvas_size=(1080, 1920), renderer=renderer)

    # 测试合成多个单词
    words_data = [
        ("Spring", 1.2, (400, 900), 1.0),
        ("Damping", 1.0, (680, 900), 0.9),
        ("Physics", 0.8, (900, 900), 0.7),
    ]

    frame = buffer.composite_words(words_data)
    frame.save("test_composite_frame.png")

    print("Test composite frame saved!")

    # 测试字幕图层
    active_words = [("One", 1.1), ("Two", 1.0), ("Three", 0.9)]
    subtitle_layer = create_subtitle_layer(
        active_words,
        (1080, 1920),
        base_y_position=1500,
        renderer=renderer
    )
    subtitle_layer.save("test_subtitle_layer.png")

    print("Test subtitle layer saved!")
