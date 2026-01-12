# Source Code Modules Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
核心业务逻辑模块集合：包含SRT解析、物理动画、文字渲染、视频合成、字体管理和硬件加速六大子系统。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `parser/` | [Module] SRT解析与单词拆分 | parse_srt(), tokenize_words() |
| `physics/` | [Module] 物理动画系统 | SpringDamper, AnimationCurve |
| `renderer/` | [Module] 文字渲染引擎 | TextRenderer, FrameBuffer |
| `compositor/` | [Module] 视频合成器 | VideoCompositor, composite_video() |
| `fonts/` | [Module] 字体管理和下载 | FontManager, FontLoader |
| `hardware/` | [Module] 硬件加速检测 | HardwareDetector, EncoderType, build_ffmpeg_encode_command() |
| `utils/` | [Module] 工具函数 | get_fonts_dir(), is_frozen() |

## Dependencies

- IN: {原始SRT, 视频流, 物理参数, 系统硬件信息}
- OUT: {单词时间戳, 动画曲线, RGBA帧, 输出视频}

## Key Features
- 模块化设计，职责分离
- 类型注解完整（Python 3.8+ Type Hints）
- 遵循PEP 8代码规范
- 硬件加速支持（VideoToolbox/NVENC/QSV/AMF）
- 跨平台硬件检测
