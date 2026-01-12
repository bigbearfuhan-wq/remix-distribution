# @Manifest: [Auto-Update req: true] -> 工具函数模块入口
# @IO: IN={} OUT={get_base_path(), get_fonts_dir()}
# @Role: [Module] 导出路径处理和其他工具函数

from .paths import get_base_path, get_fonts_dir

__all__ = ['get_base_path', 'get_fonts_dir']
