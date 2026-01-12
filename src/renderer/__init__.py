# @Manifest: [Auto-Update req: true] -> Renderer模块初始化
# @IO: IN={N/A} OUT={公共接口导出}
# @Role: [Module] 导出文字渲染和帧缓冲的公共接口

from .text_renderer import TextRenderer
from .frame_buffer import FrameBuffer, composite_frame_with_words, create_subtitle_layer

__all__ = [
    'TextRenderer',
    'FrameBuffer',
    'composite_frame_with_words',
    'create_subtitle_layer',
]
