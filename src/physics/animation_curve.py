# @Manifest: [Auto-Update req: true] -> 动画曲线生成器
# @IO: IN={WordToken列表, 物理参数, fps} OUT={动画关键帧, AnimationCurve类}
# @Role: [Generator] 为每个单词生成完整的动画曲线，管理时间轴上的关键帧

import numpy as np
from typing import Dict, List, Tuple
from .spring_damper import SpringDamper


class AnimationCurve:
    """
    动画曲线生成器

    功能：
        1. 为每个单词生成弹性动画曲线
        2. 管理全局时间轴上的关键帧
        3. 支持查询任意时间点的动画状态
    """

    def __init__(
        self,
        stiffness: float = 300.0,
        damping: float = 20.0,
        mass: float = 1.0,
        initial_scale: float = 0.0,
        target_scale: float = 1.0
    ):
        """
        初始化动画曲线生成器

        Args:
            stiffness: 弹簧刚度
            damping: 阻尼系数
            mass: 质量
            initial_scale: 初始缩放比例
            target_scale: 目标缩放比例
        """
        self.simulator = SpringDamper(stiffness, damping, mass)
        self.initial_scale = initial_scale
        self.target_scale = target_scale

        # 缓存：{word_id: (start_time, end_time, scale_curve)}
        self.curves_cache: Dict[int, Tuple[float, float, np.ndarray]] = {}

    def generate_curve_for_word(
        self,
        word_id: int,
        start_time: float,
        end_time: float,
        fps: int
    ) -> np.ndarray:
        """
        为单个单词生成动画曲线

        Args:
            word_id: 单词ID（用于缓存）
            start_time: 开始时间（秒）
            end_time: 结束时间（秒）
            fps: 帧率

        Returns:
            np.ndarray: 动画曲线（每一帧的缩放值）
        """
        # 检查缓存
        if word_id in self.curves_cache:
            cached_start, cached_end, cached_curve = self.curves_cache[word_id]
            if cached_start == start_time and cached_end == end_time:
                return cached_curve

        # 生成新曲线
        duration = end_time - start_time
        curve = self.simulator.simulate(
            target=self.target_scale,
            initial_value=self.initial_scale,
            duration=duration,
            fps=fps
        )

        # 缓存
        self.curves_cache[word_id] = (start_time, end_time, curve)

        return curve

    def get_scale_at_time(
        self,
        word_id: int,
        start_time: float,
        end_time: float,
        current_time: float,
        fps: int
    ) -> float:
        """
        获取指定时间点的缩放值

        Args:
            word_id: 单词ID
            start_time: 单词开始时间（秒）
            end_time: 单词结束时间（秒）
            current_time: 当前时间（秒）
            fps: 帧率

        Returns:
            float: 当前时间的缩放值

        Note:
            如果 current_time 不在 [start_time, end_time) 范围内，返回 0.0
        """
        if current_time < start_time or current_time >= end_time:
            return 0.0

        # 生成曲线（或从缓存获取）
        curve = self.generate_curve_for_word(word_id, start_time, end_time, fps)

        # 计算当前时间对应的帧索引
        elapsed_time = current_time - start_time
        frame_index = int(elapsed_time * fps)

        # 边界检查
        if frame_index < 0:
            return self.initial_scale
        if frame_index >= len(curve):
            return self.target_scale

        return curve[frame_index]

    def generate_keyframes_for_timeline(
        self,
        word_tokens: List[Tuple[int, str, float, float]],
        total_duration: float,
        fps: int
    ) -> Dict[int, np.ndarray]:
        """
        为整个时间轴生成关键帧

        Args:
            word_tokens: 单词列表 [(word_id, word, start_time, end_time), ...]
            total_duration: 总时长（秒）
            fps: 帧率

        Returns:
            Dict[int, np.ndarray]: {word_id: scale_curve}

        Example:
            >>> curve_gen = AnimationCurve()
            >>> tokens = [(0, "One", 0.0, 0.72), (1, "Two", 1.0, 1.72)]
            >>> keyframes = curve_gen.generate_keyframes_for_timeline(tokens, 3.0, 30)
            >>> print(keyframes[0].shape)
            (22,)  # 0.72s * 30fps ≈ 22 frames
        """
        keyframes = {}

        for word_id, word, start_time, end_time in word_tokens:
            curve = self.generate_curve_for_word(word_id, start_time, end_time, fps)
            keyframes[word_id] = curve

        return keyframes

    def clear_cache(self):
        """清空缓存"""
        self.curves_cache.clear()


def create_animation_timeline(
    word_tokens: List[Tuple[int, str, float, float]],
    stiffness: float,
    damping: float,
    mass: float,
    fps: int
) -> AnimationCurve:
    """
    快捷函数：创建动画时间轴

    Args:
        word_tokens: 单词列表 [(word_id, word, start_time, end_time), ...]
        stiffness: 刚度
        damping: 阻尼
        mass: 质量
        fps: 帧率

    Returns:
        AnimationCurve: 动画曲线生成器

    Example:
        >>> tokens = [(0, "One", 0.0, 0.72)]
        >>> timeline = create_animation_timeline(tokens, 300, 20, 1.0, 30)
        >>> scale = timeline.get_scale_at_time(0, 0.0, 0.72, 0.3, 30)
        >>> print(scale)
        0.85
    """
    curve_gen = AnimationCurve(stiffness, damping, mass)

    # 预生成所有曲线
    for word_id, word, start_time, end_time in word_tokens:
        curve_gen.generate_curve_for_word(word_id, start_time, end_time, fps)

    return curve_gen


if __name__ == "__main__":
    # 测试代码
    import matplotlib.pyplot as plt

    # 创建测试数据
    test_tokens = [
        (0, "One", 0.0, 0.9),
        (1, "Two", 1.0, 1.9),
        (2, "Three", 2.0, 2.9),
    ]

    # 创建动画曲线生成器
    curve_gen = AnimationCurve(stiffness=300, damping=20, mass=1.0)

    # 生成关键帧
    keyframes = curve_gen.generate_keyframes_for_timeline(test_tokens, 3.0, 30)

    # 可视化
    fig, axes = plt.subplots(3, 1, figsize=(10, 8))

    for idx, (word_id, word, start_time, end_time) in enumerate(test_tokens):
        curve = keyframes[word_id]
        time_axis = np.linspace(start_time, end_time, len(curve))

        axes[idx].plot(time_axis, curve, linewidth=2)
        axes[idx].axhline(y=1.0, color='r', linestyle='--', alpha=0.5)
        axes[idx].set_title(f'Word: "{word}"')
        axes[idx].set_ylabel('Scale')
        axes[idx].grid(True, alpha=0.3)

    axes[-1].set_xlabel('Time (s)')
    plt.tight_layout()
    plt.show()

    print("Keyframes generated successfully!")
    for word_id in keyframes:
        print(f"Word {word_id}: {len(keyframes[word_id])} frames")
