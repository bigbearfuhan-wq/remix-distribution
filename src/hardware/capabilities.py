# @Manifest: [Auto-Update req: true] -> 硬件能力数据类定义
# @IO: IN={} OUT={Platform, GPUVendor, EncoderType, HardwareCapabilities}
# @Role: [DataClass] 定义硬件检测相关的枚举和数据类，支持GPU渲染加速检测

"""
硬件能力定义模块

定义了平台类型、GPU厂商、编码器类型等枚举，
以及硬件能力的数据类结构。
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


class Platform(Enum):
    """操作系统平台"""
    MACOS = auto()
    WINDOWS = auto()
    LINUX = auto()
    UNKNOWN = auto()


class GPUVendor(Enum):
    """GPU厂商"""
    APPLE = auto()      # Apple Silicon (M1/M2/M3/M4)
    NVIDIA = auto()     # NVIDIA GPU
    AMD = auto()        # AMD GPU
    INTEL = auto()      # Intel GPU (集成/独立)
    UNKNOWN = auto()    # 未知或无GPU


class EncoderType(Enum):
    """视频编码器类型"""
    # 硬件编码器
    H264_VIDEOTOOLBOX = "h264_videotoolbox"  # macOS VideoToolbox
    H264_NVENC = "h264_nvenc"                # NVIDIA NVENC
    H264_QSV = "h264_qsv"                    # Intel Quick Sync
    H264_AMF = "h264_amf"                    # AMD AMF

    # HEVC 硬件编码器
    HEVC_VIDEOTOOLBOX = "hevc_videotoolbox"  # macOS VideoToolbox HEVC
    HEVC_NVENC = "hevc_nvenc"                # NVIDIA NVENC HEVC
    HEVC_QSV = "hevc_qsv"                    # Intel Quick Sync HEVC
    HEVC_AMF = "hevc_amf"                    # AMD AMF HEVC

    # 软件编码器（CPU回退）
    LIBX264 = "libx264"                      # 软件 H.264
    LIBX265 = "libx265"                      # 软件 HEVC

    @property
    def is_hardware_accelerated(self) -> bool:
        """判断是否为硬件加速编码器"""
        return self not in (EncoderType.LIBX264, EncoderType.LIBX265)

    @property
    def display_name(self) -> str:
        """获取显示名称"""
        names = {
            EncoderType.H264_VIDEOTOOLBOX: "Apple VideoToolbox H.264",
            EncoderType.H264_NVENC: "NVIDIA NVENC H.264",
            EncoderType.H264_QSV: "Intel Quick Sync H.264",
            EncoderType.H264_AMF: "AMD AMF H.264",
            EncoderType.HEVC_VIDEOTOOLBOX: "Apple VideoToolbox HEVC",
            EncoderType.HEVC_NVENC: "NVIDIA NVENC HEVC",
            EncoderType.HEVC_QSV: "Intel Quick Sync HEVC",
            EncoderType.HEVC_AMF: "AMD AMF HEVC",
            EncoderType.LIBX264: "libx264 (CPU)",
            EncoderType.LIBX265: "libx265 (CPU)",
        }
        return names.get(self, self.value)


@dataclass
class HardwareCapabilities:
    """
    硬件能力检测结果

    包含平台信息、GPU信息、可用编码器列表等。
    """
    # 平台信息
    platform: Platform = Platform.UNKNOWN
    platform_version: str = ""
    architecture: str = ""  # arm64, x86_64, etc.

    # Apple Silicon 专属
    is_apple_silicon: bool = False
    apple_chip_model: str = ""  # M1, M2, M3, M4, etc.

    # GPU 信息
    gpu_vendor: GPUVendor = GPUVendor.UNKNOWN
    gpu_name: str = ""
    gpu_memory_mb: int = 0

    # 可用编码器
    available_encoders: List[EncoderType] = field(default_factory=list)
    recommended_encoder: EncoderType = EncoderType.LIBX264

    # 其他加速能力
    metal_available: bool = False      # macOS Metal
    cuda_available: bool = False       # NVIDIA CUDA
    opencl_available: bool = False     # OpenCL

    # GPU渲染加速能力（新增）
    cupy_available: bool = False           # CuPy是否可用（GPU数组计算）
    nvdec_available: bool = False          # NVDEC解码器是否可用
    gpu_compute_capability: str = ""       # GPU计算能力版本 (如 "8.6" for RTX 30xx)
    gpu_memory_total_mb: int = 0           # GPU总显存 (MB)
    gpu_memory_free_mb: int = 0            # GPU可用显存 (MB)
    cuda_version: str = ""                 # CUDA版本 (如 "12.1")

    # FFmpeg 信息
    ffmpeg_version: str = ""
    ffmpeg_path: str = ""

    def __post_init__(self):
        """初始化后确保 libx264 始终可用作回退"""
        if EncoderType.LIBX264 not in self.available_encoders:
            self.available_encoders.append(EncoderType.LIBX264)

    @property
    def has_hardware_acceleration(self) -> bool:
        """是否有硬件加速可用"""
        return any(enc.is_hardware_accelerated for enc in self.available_encoders)

    @property
    def best_h264_encoder(self) -> EncoderType:
        """获取最佳 H.264 编码器"""
        h264_encoders = [
            enc for enc in self.available_encoders
            if enc.value.startswith('h264_') or enc == EncoderType.LIBX264
        ]

        # 优先级：videotoolbox > nvenc > qsv > amf > libx264
        priority = [
            EncoderType.H264_VIDEOTOOLBOX,
            EncoderType.H264_NVENC,
            EncoderType.H264_QSV,
            EncoderType.H264_AMF,
            EncoderType.LIBX264,
        ]

        for encoder in priority:
            if encoder in h264_encoders:
                return encoder

        return EncoderType.LIBX264

    def to_dict(self) -> dict:
        """转换为字典（便于日志和序列化）"""
        return {
            "platform": self.platform.name,
            "platform_version": self.platform_version,
            "architecture": self.architecture,
            "is_apple_silicon": self.is_apple_silicon,
            "apple_chip_model": self.apple_chip_model,
            "gpu_vendor": self.gpu_vendor.name,
            "gpu_name": self.gpu_name,
            "gpu_memory_mb": self.gpu_memory_mb,
            "available_encoders": [enc.value for enc in self.available_encoders],
            "recommended_encoder": self.recommended_encoder.value,
            "has_hardware_acceleration": self.has_hardware_acceleration,
            "metal_available": self.metal_available,
            "cuda_available": self.cuda_available,
            "ffmpeg_version": self.ffmpeg_version,
            # GPU渲染加速信息
            "cupy_available": self.cupy_available,
            "nvdec_available": self.nvdec_available,
            "gpu_compute_capability": self.gpu_compute_capability,
            "gpu_memory_total_mb": self.gpu_memory_total_mb,
            "gpu_memory_free_mb": self.gpu_memory_free_mb,
            "cuda_version": self.cuda_version,
        }

    @property
    def has_gpu_rendering(self) -> bool:
        """是否支持GPU渲染加速"""
        return self.cupy_available

    def __str__(self) -> str:
        """友好的字符串表示"""
        lines = [
            f"Platform: {self.platform.name} ({self.architecture})",
        ]

        if self.is_apple_silicon:
            lines.append(f"Apple Silicon: {self.apple_chip_model}")

        if self.gpu_name:
            lines.append(f"GPU: {self.gpu_name}")
            if self.gpu_memory_total_mb > 0:
                lines.append(f"GPU Memory: {self.gpu_memory_total_mb} MB (Free: {self.gpu_memory_free_mb} MB)")
            if self.gpu_compute_capability:
                lines.append(f"Compute Capability: {self.gpu_compute_capability}")

        if self.cuda_version:
            lines.append(f"CUDA Version: {self.cuda_version}")

        lines.append(f"Recommended Encoder: {self.recommended_encoder.display_name}")
        lines.append(f"Hardware Acceleration: {'Yes' if self.has_hardware_acceleration else 'No'}")

        # GPU渲染加速状态
        lines.append(f"GPU Rendering (CuPy): {'Yes' if self.cupy_available else 'No'}")
        lines.append(f"NVDEC Decoding: {'Yes' if self.nvdec_available else 'No'}")

        return "\n".join(lines)
