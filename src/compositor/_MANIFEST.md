# Compositor Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
基于OpenCV的视频合成器：逐帧读取原始视频，叠加字幕RGBA图层，通过Alpha混合重新编码输出。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `video_compositor.py` | [Compositor] 视频合成器 | VideoCompositor, composite_video() |

## Dependencies
- IN: {原始视频, WordToken列表, 动画曲线, 渲染器}
- OUT: {合成后的视频文件}

## Key Features
- OpenCV VideoCapture/VideoWriter
- 逐帧Alpha Blending
- 保持原始视频元数据（分辨率、帧率、编码）
