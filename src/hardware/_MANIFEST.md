# Hardware Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture

硬件加速检测和配置模块。自动检测当前系统的硬件能力，
选择最优的视频编码器，为 FFmpeg 提供优化的参数配置。

## Module Index

| File | Role | Public Exports |
|------|------|----------------|
| `__init__.py` | [Module] 模块入口 | 所有公共接口 |
| `capabilities.py` | [DataClass] 数据类定义 | `Platform`, `GPUVendor`, `EncoderType`, `HardwareCapabilities` |
| `detector.py` | [Detector] 硬件检测 | `HardwareDetector`, `get_hardware_info()` |
| `encoders.py` | [Config] 编码器配置 | `EncoderConfig`, `EncoderConfigFactory`, `build_ffmpeg_encode_command()` |

## Dependencies

- IN: {系统信息, FFmpeg}
- OUT: {HardwareCapabilities, FFmpeg命令参数}

## Key Features

- 自动检测操作系统平台 (macOS/Windows/Linux)
- 检测 Apple Silicon (M1/M2/M3/M4)
- 检测 NVIDIA/AMD/Intel GPU
- 检测可用的硬件视频编码器
- 自动选择最优编码器
- 为各编码器提供优化的 FFmpeg 参数
- 支持优雅降级到 CPU 软件编码

## Supported Encoders

| 平台 | 编码器 | 说明 |
|------|--------|------|
| macOS | h264_videotoolbox | Apple VideoToolbox H.264 |
| macOS | hevc_videotoolbox | Apple VideoToolbox HEVC |
| NVIDIA | h264_nvenc | NVIDIA NVENC H.264 |
| NVIDIA | hevc_nvenc | NVIDIA NVENC HEVC |
| Intel | h264_qsv | Intel Quick Sync H.264 |
| Intel | hevc_qsv | Intel Quick Sync HEVC |
| AMD | h264_amf | AMD AMF H.264 |
| AMD | hevc_amf | AMD AMF HEVC |
| 通用 | libx264 | 软件 H.264 (回退) |
| 通用 | libx265 | 软件 HEVC (回退) |

## Usage Example

```python
from src.hardware import HardwareDetector, build_ffmpeg_encode_command

# 检测硬件
caps = HardwareDetector.detect(verbose=True)

# 获取推荐编码器
encoder = caps.recommended_encoder
print(f"Using: {encoder.display_name}")

# 构建 FFmpeg 命令
cmd = build_ffmpeg_encode_command(
    input_path="input.mp4",
    output_path="output.mp4",
    encoder_type=encoder,
    width=1920, height=1080, fps=30,
    quality="high"
)
```
