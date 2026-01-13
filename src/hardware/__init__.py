# @Manifest: [Auto-Update req: true] -> 硬件加速模块入口
# @IO: IN={} OUT={HardwareDetector, EncoderType, HardwareCapabilities, GPUAccelerator, ...}
# @Role: [Module] 导出硬件检测、编码器配置和GPU渲染加速的公共接口

"""
硬件加速模块

提供跨平台的硬件加速检测、FFmpeg 编码器配置和GPU渲染加速。
支持 macOS (VideoToolbox), Windows/Linux (NVENC/QSV/AMF)。
支持 CuPy GPU渲染加速（NVIDIA CUDA）。

Usage:
    from src.hardware import HardwareDetector, EncoderType

    # 检测硬件
    caps = HardwareDetector.detect(verbose=True)
    print(f"Recommended encoder: {caps.recommended_encoder}")
    print(f"GPU Rendering: {caps.cupy_available}")

    # 构建 FFmpeg 命令
    from src.hardware import build_ffmpeg_encode_command
    cmd = build_ffmpeg_encode_command(
        input_path="input.mp4",
        output_path="output.mp4",
        encoder_type=caps.recommended_encoder,
        width=1920, height=1080, fps=30
    )

    # GPU渲染加速
    from src.hardware import GPUAccelerator
    accelerator = GPUAccelerator()
    resized = accelerator.resize_lanczos(image, (800, 600))
"""

from .capabilities import (
    Platform,
    GPUVendor,
    EncoderType,
    HardwareCapabilities,
)

from .detector import (
    HardwareDetector,
    get_hardware_info,
)

from .encoders import (
    EncoderConfig,
    EncoderConfigFactory,
    build_ffmpeg_encode_command,
    get_encoder_display_info,
)

from .gpu_accelerator import (
    GPUAccelerator,
    CUPY_AVAILABLE,
    create_accelerator,
)


__all__ = [
    # 数据类和枚举
    "Platform",
    "GPUVendor",
    "EncoderType",
    "HardwareCapabilities",
    # 检测器
    "HardwareDetector",
    "get_hardware_info",
    # 编码器配置
    "EncoderConfig",
    "EncoderConfigFactory",
    "build_ffmpeg_encode_command",
    "get_encoder_display_info",
    # GPU渲染加速
    "GPUAccelerator",
    "CUPY_AVAILABLE",
    "create_accelerator",
]
