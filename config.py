# @Manifest: [Auto-Update req: true] -> 全局配置管理模块
# @IO: IN={命令行参数, 默认值} OUT={AnimationConfig, RenderConfig, VideoConfig, FontConfig, HardwareConfig}
# @Role: [Config] 管理物理参数、渲染参数、视频参数、字体参数、硬件编码和GPU渲染加速的配置类

from dataclasses import dataclass
from typing import Tuple, Optional, Literal


@dataclass
class AnimationConfig:
    """物理动画参数配置"""
    stiffness: float = 300.0      # 弹簧刚度 (k)
    damping: float = 20.0          # 阻尼系数 (c)
    mass: float = 1.0              # 质量 (m)
    target_scale: float = 1.0      # 目标缩放比例
    initial_scale: float = 0.0     # 初始缩放比例
    animation_duration: float = 0.9  # 动画持续时间（秒）


@dataclass
class FontConfig:
    """字体参数配置"""
    family: str = "Montserrat"               # 字体家族名称
    weight: int = 900                        # 字体粗细 (100-900)
    italic: bool = True                      # 是否为斜体
    size: int = 160                          # 字体大小（像素）
    color: Tuple[int, int, int, int] = (255, 255, 255, 255)  # RGBA
    auto_download: bool = True               # 字体不存在时是否自动下载


@dataclass
class RenderConfig:
    """文字渲染参数配置"""
    font: Optional[FontConfig] = None        # 字体配置（如果为None，使用默认FontConfig）
    stroke_width: int = 2                    # 描边宽度
    stroke_color: Tuple[int, int, int, int] = (0, 0, 0, 255)  # RGBA描边颜色
    text_position_y: int = 960               # 文字Y坐标（1080x1920竖屏，960=垂直居中）
    text_align: str = "center"               # 文字对齐方式

    # 向后兼容的属性（已弃用，使用font.xxx代替）
    @property
    def font_size(self) -> int:
        return self.font.size if self.font else 60

    @property
    def font_color(self) -> Tuple[int, int, int, int]:
        return self.font.color if self.font else (255, 255, 255, 255)

    @property
    def font_family(self) -> str:
        return self.font.family if self.font else "Arial"

    def __post_init__(self):
        """初始化后处理：如果font为None，创建默认FontConfig"""
        if self.font is None:
            self.font = FontConfig()


@dataclass
class VideoConfig:
    """视频处理参数配置"""
    input_video_path: str = "素材视频.mp4"
    input_srt_path: str = "素材字幕.srt"
    output_video_path: str = "output/result.mp4"
    codec: str = "mp4v"  # 输出编码器
    preserve_audio: bool = True


@dataclass
class HardwareConfig:
    """
    硬件加速配置

    控制视频编码和GPU渲染的硬件加速行为。
    """
    # ==================== 视频编码硬件加速 ====================

    # 是否启用硬件编码加速（默认启用）
    use_hardware_acceleration: bool = True

    # 首选编码器
    # auto: 自动检测最佳编码器
    # videotoolbox: macOS VideoToolbox (Apple Silicon/Intel Mac)
    # nvenc: NVIDIA NVENC
    # qsv: Intel Quick Sync
    # amf: AMD AMF
    # libx264: 软件编码（CPU）
    preferred_encoder: Literal["auto", "videotoolbox", "nvenc", "qsv", "amf", "libx264"] = "auto"

    # 硬件编码失败时是否回退到 CPU
    fallback_to_cpu: bool = True

    # 是否显示详细的硬件检测信息
    verbose_detection: bool = False

    # 编码质量
    # low: 快速预览
    # medium: 平衡
    # high: 高质量（默认）
    # ultra: 最高质量
    encoding_quality: Literal["low", "medium", "high", "ultra"] = "high"

    # 编码速度预设
    # fast: 快速编码
    # medium: 平衡
    # slow: 高质量但慢
    encoding_preset: Literal["fast", "medium", "slow"] = "medium"

    # ==================== GPU渲染加速 (CuPy) ====================

    # 是否启用GPU渲染加速（LANCZOS缩放、Alpha混合等）
    # 需要安装CuPy和NVIDIA CUDA
    use_gpu_rendering: bool = True

    # 是否启用NVDEC视频解码（需要NVIDIA GPU）
    use_nvdec: bool = True

    # GPU不可用时是否显示警告
    show_gpu_warning: bool = True

    # GPU显存限制（MB），0表示不限制
    gpu_memory_limit_mb: int = 0
