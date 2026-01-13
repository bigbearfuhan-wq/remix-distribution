# Hardware Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture

硬件加速检测和配置模块。自动检测当前系统的硬件能力，
选择最优的视频编码器，为 FFmpeg 提供优化的参数配置。
支持 CuPy GPU 渲染加速（LANCZOS缩放、Alpha混合等）。

## Module Index

| File | Role | Public Exports |
|------|------|----------------|
| `__init__.py` | [Module] 模块入口 | 所有公共接口 |
| `capabilities.py` | [DataClass] 数据类定义 | `Platform`, `GPUVendor`, `EncoderType`, `HardwareCapabilities` |
| `detector.py` | [Detector] 硬件检测 | `HardwareDetector`, `get_hardware_info()` |
| `encoders.py` | [Config] 编码器配置 | `EncoderConfig`, `EncoderConfigFactory`, `build_ffmpeg_encode_command()` |
| `gpu_accelerator.py` | [Accelerator] GPU渲染加速 | `GPUAccelerator`, `CUPY_AVAILABLE`, `create_accelerator()` |

## Dependencies

- IN: {系统信息, FFmpeg, CuPy(可选)}
- OUT: {HardwareCapabilities, FFmpeg命令参数, GPUAccelerator}

## Key Features

### 硬件检测
- 自动检测操作系统平台 (macOS/Windows/Linux)
- 检测 Apple Silicon (M1/M2/M3/M4)
- 检测 NVIDIA/AMD/Intel GPU
- 检测 CUDA 版本和显存信息
- 检测 CuPy 可用性（GPU渲染加速）
- 检测 NVDEC 可用性（GPU视频解码）
- 检测可用的硬件视频编码器

### 视频编码加速
- 自动选择最优编码器
- 为各编码器提供优化的 FFmpeg 参数
- 支持优雅降级到 CPU 软件编码

### GPU渲染加速 (CuPy)
- LANCZOS 高质量缩放（10-15x提升）
- Alpha 混合（8-12x提升）
- 帧混合（10-15x提升）
- 无GPU时自动回退CPU实现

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
from src.hardware import HardwareDetector, build_ffmpeg_encode_command, GPUAccelerator

# 检测硬件
caps = HardwareDetector.detect(verbose=True)

# 获取推荐编码器
encoder = caps.recommended_encoder
print(f"Using: {encoder.display_name}")
print(f"GPU Rendering: {caps.cupy_available}")

# 构建 FFmpeg 命令
cmd = build_ffmpeg_encode_command(
    input_path="input.mp4",
    output_path="output.mp4",
    encoder_type=encoder,
    width=1920, height=1080, fps=30,
    quality="high"
)

# GPU渲染加速
accelerator = GPUAccelerator()
resized = accelerator.resize_lanczos(image, (800, 600))
```

## GPU加速安装

```bash
# 检查 CUDA 版本
nvidia-smi

# 安装 CuPy（根据 CUDA 版本选择）
pip install cupy-cuda12x  # CUDA 12.x
pip install cupy-cuda11x  # CUDA 11.x
```
