# Renderer Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
基于Pillow的RGBA文字渲染引擎：支持中心锚点缩放变换，管理多单词的帧缓冲和Alpha混合。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `text_renderer.py` | [Renderer] 单词文字渲染器 | TextRenderer, render_word() |
| `frame_buffer.py` | [Buffer] 帧缓冲管理器 | FrameBuffer, composite_frame() |

## Dependencies
- IN: {单词文本, 缩放值, 位置, 字体参数}
- OUT: {RGBA图像, 合成帧}

## Key Features
- 中心锚点缩放变换（Transform Origin = Center）
- 支持字体、大小、颜色、描边
- 多单词Alpha混合到同一帧
