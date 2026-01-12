# @Manifest: [Auto-Update req: true] -> Physics模块初始化
# @IO: IN={N/A} OUT={公共接口导出}
# @Role: [Module] 导出物理模拟和动画曲线的公共接口

from .spring_damper import SpringDamper, simulate_scale_animation
from .animation_curve import AnimationCurve, create_animation_timeline

__all__ = [
    'SpringDamper',
    'simulate_scale_animation',
    'AnimationCurve',
    'create_animation_timeline',
]
