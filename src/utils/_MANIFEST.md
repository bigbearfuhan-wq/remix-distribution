# Utils Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture

工具函数模块，提供跨平台兼容的路径处理和资源管理功能。
主要解决PyInstaller打包后的资源路径问题。

## Module Index

| File | Role | Public Exports |
|------|------|----------------|
| `__init__.py` | [Module] 模块入口 | get_base_path(), get_fonts_dir() |
| `paths.py` | [Utility] 路径工具 | get_base_path(), get_fonts_dir(), get_resource_path(), is_frozen() |

## Dependencies

- IN: {sys, os}
- OUT: {资源路径字符串}

## Key Features

- PyInstaller打包兼容的资源路径获取
- 开发环境与打包环境自动切换
- 统一的资源访问接口
