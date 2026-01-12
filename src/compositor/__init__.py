# @Manifest: [Auto-Update req: true] -> Compositor模块初始化
# @IO: IN={N/A} OUT={公共接口导出}
# @Role: [Module] 导出视频合成器的公共接口

from .video_compositor import VideoCompositor, composite_video

__all__ = [
    'VideoCompositor',
    'composite_video',
]
