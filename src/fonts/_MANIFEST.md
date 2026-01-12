# Fonts Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
字体管理模块负责自动下载、缓存和加载字体文件。支持从Google Fonts自动下载Montserrat等字体，提供统一的字体加载接口，并通过缓存机制优化性能。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `__init__.py` | [Module] 模块初始化 | FontLoader, FontManager |
| `font_loader.py` | [Loader] 字体文件加载器 | FontLoader, load_font() |
| `font_manager.py` | [Manager] 字体管理和缓存 | FontManager, get_font(), download_font() |

## Dependencies
- IN: {字体文件路径, 字体family/weight/style参数, Google Fonts API}
- OUT: {PIL.ImageFont对象, 字体文件路径}

## Key Features
- 从本地文件系统加载TTF/OTF字体
- 自动从Google Fonts下载缺失的字体
- 字体对象缓存以提升性能
- 支持字体family、weight、italic样式查询
- 跨平台路径处理
