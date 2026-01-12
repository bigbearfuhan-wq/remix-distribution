# Physics Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture
基于胡克定律的欠阻尼谐振子系统：通过数值积分求解二阶微分方程 F = -kx - cv，生成弹性动画曲线。

## Module Index
| File | Role | Public Exports |
|------|------|----------------|
| `spring_damper.py` | [Simulator] 弹簧阻尼物理模拟器 | SpringDamper, simulate() |
| `animation_curve.py` | [Generator] 动画曲线生成器 | AnimationCurve, generate_keyframes() |

## Dependencies
- IN: {目标值, 刚度k, 阻尼c, 质量m, 帧率fps, 持续时间}
- OUT: {时间序列的缩放值, 关键帧数组}

## Key Features
- 欠阻尼谐振子数值解（欧拉积分法）
- 可调参数：Stiffness, Damping, Mass
- 支持过冲（Overshoot）和回弹效果
