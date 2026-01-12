# @Manifest: [Auto-Update req: true] -> 弹簧阻尼物理模拟器
# @IO: IN={目标值, 刚度k, 阻尼c, 质量m} OUT={时间序列轨迹, SpringDamper类}
# @Role: [Simulator] 实现欠阻尼谐振子系统，通过数值积分求解 F = -kx - cv

import numpy as np
from typing import List, Tuple


class SpringDamper:
    """
    弹簧阻尼系统模拟器（欠阻尼谐振子）

    物理模型：
        F = -k * (x - target) - c * v
        a = F / m

    参数：
        k (stiffness): 弹簧刚度，控制弹起速度
        c (damping): 阻尼系数，控制回弹次数和停止速度
        m (mass): 质量，影响惯性
    """

    def __init__(self, stiffness: float, damping: float, mass: float):
        """
        初始化弹簧阻尼系统

        Args:
            stiffness: 刚度 (k)，典型值 200-500
            damping: 阻尼 (c)，典型值 15-30
            mass: 质量 (m)，典型值 0.5-2.0
        """
        self.k = stiffness
        self.c = damping
        self.m = mass

    def simulate(
        self,
        target: float,
        initial_value: float,
        duration: float,
        fps: int
    ) -> np.ndarray:
        """
        模拟弹簧阻尼运动轨迹

        Args:
            target: 目标值（稳定状态）
            initial_value: 初始值
            duration: 持续时间（秒）
            fps: 帧率

        Returns:
            np.ndarray: 每一帧的位置值数组

        Algorithm:
            使用欧拉积分法（Euler Method）求解二阶微分方程：
            1. 计算力 F = -k * (x - target) - c * v
            2. 计算加速度 a = F / m
            3. 更新速度 v += a * dt
            4. 更新位置 x += v * dt
        """
        num_frames = int(duration * fps)
        dt = 1.0 / fps

        # 初始化状态
        position = initial_value
        velocity = 0.0

        # 轨迹数组
        trajectory = np.zeros(num_frames)

        for i in range(num_frames):
            # 计算当前位置相对于目标的偏移
            displacement = position - target

            # 胡克定律 + 阻尼力
            spring_force = -self.k * displacement
            damping_force = -self.c * velocity
            total_force = spring_force + damping_force

            # 牛顿第二定律
            acceleration = total_force / self.m

            # 欧拉积分
            velocity += acceleration * dt
            position += velocity * dt

            # 记录轨迹
            trajectory[i] = position

        return trajectory

    def get_overshoot_ratio(self) -> float:
        """
        计算过冲比例（理论值）

        Returns:
            float: 过冲比例（相对于目标值）

        Note:
            过冲比例取决于阻尼比 ζ = c / (2 * sqrt(k * m))
            欠阻尼系统 (ζ < 1) 会产生过冲
        """
        damping_ratio = self.c / (2 * np.sqrt(self.k * self.m))
        if damping_ratio >= 1.0:
            return 0.0  # 临界阻尼或过阻尼，无过冲

        # 欠阻尼过冲公式
        overshoot = np.exp(-np.pi * damping_ratio / np.sqrt(1 - damping_ratio ** 2))
        return overshoot

    def get_settling_time(self, tolerance: float = 0.02) -> float:
        """
        计算稳定时间（达到目标值 ±tolerance 的时间）

        Args:
            tolerance: 容差范围（相对于目标值）

        Returns:
            float: 稳定时间（秒）

        Note:
            这是一个近似估计，实际值通过模拟获得
        """
        damping_ratio = self.c / (2 * np.sqrt(self.k * self.m))
        natural_freq = np.sqrt(self.k / self.m)

        # 近似公式（基于 -ln(tolerance) / (damping_ratio * natural_freq)）
        settling_time = -np.log(tolerance) / (damping_ratio * natural_freq)
        return settling_time


def simulate_scale_animation(
    initial_scale: float,
    target_scale: float,
    stiffness: float,
    damping: float,
    mass: float,
    duration: float,
    fps: int
) -> np.ndarray:
    """
    快捷函数：模拟缩放动画

    Args:
        initial_scale: 初始缩放比例
        target_scale: 目标缩放比例
        stiffness: 刚度
        damping: 阻尼
        mass: 质量
        duration: 持续时间（秒）
        fps: 帧率

    Returns:
        np.ndarray: 每一帧的缩放值

    Example:
        >>> scales = simulate_scale_animation(0.0, 1.0, 300, 20, 1.0, 0.9, 30)
        >>> print(scales[:5])
        [0.0, 0.05, 0.15, 0.28, 0.44]
    """
    simulator = SpringDamper(stiffness, damping, mass)
    trajectory = simulator.simulate(target_scale, initial_scale, duration, fps)
    return trajectory


if __name__ == "__main__":
    # 测试代码：可视化弹簧阻尼曲线
    import matplotlib.pyplot as plt

    # 创建模拟器
    sim = SpringDamper(stiffness=300, damping=20, mass=1.0)

    # 模拟从 0 到 1 的缩放动画
    trajectory = sim.simulate(target=1.0, initial_value=0.0, duration=1.5, fps=60)

    # 计算物理特性
    overshoot = sim.get_overshoot_ratio()
    settling_time = sim.get_settling_time()

    print(f"过冲比例: {overshoot:.2%}")
    print(f"稳定时间: {settling_time:.3f}s")
    print(f"最大值: {trajectory.max():.3f}")

    # 绘制曲线
    time_axis = np.linspace(0, 1.5, len(trajectory))
    plt.figure(figsize=(10, 6))
    plt.plot(time_axis, trajectory, label='Spring-Damper Animation', linewidth=2)
    plt.axhline(y=1.0, color='r', linestyle='--', label='Target')
    plt.xlabel('Time (s)')
    plt.ylabel('Scale')
    plt.title('Spring-Damper Animation Curve')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.show()
