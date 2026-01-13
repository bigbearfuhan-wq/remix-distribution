# @Manifest: [Auto-Update req: true] -> GPU加速器统一接口
# @IO: IN={PIL.Image, np.ndarray} OUT={PIL.Image, np.ndarray, GPUAccelerator类}
# @Role: [Accelerator] 提供GPU/CPU自适应的图像处理接口，自动回退

"""
GPU加速器模块

提供统一的GPU加速接口，支持:
- 自动检测GPU可用性
- 失败时自动回退CPU并显示警告
- 统一的图像处理API
"""

import numpy as np
from PIL import Image
from typing import Tuple, Optional
import sys

# GPU模块（可选导入）
try:
    import cupy as cp
    from cupyx.scipy.ndimage import zoom as gpu_zoom
    CUPY_AVAILABLE = True
except ImportError:
    CUPY_AVAILABLE = False
    cp = None
    gpu_zoom = None


class GPUAccelerator:
    """
    统一GPU加速接口

    自动检测GPU可用性，提供GPU/CPU透明切换的图像处理方法。
    无GPU时显示警告并自动使用CPU实现。

    Attributes:
        gpu_available (bool): GPU是否可用
        show_warning (bool): 是否显示警告信息

    Example:
        accelerator = GPUAccelerator()
        resized = accelerator.resize_lanczos(image, (800, 600))
    """

    # 类级别标志，确保警告只显示一次
    _warning_shown = False

    def __init__(self, show_warning: bool = True):
        """
        初始化GPU加速器

        Args:
            show_warning: GPU不可用时是否显示警告
        """
        self.show_warning = show_warning
        self.gpu_available = self._init_gpu()

        if not self.gpu_available and self.show_warning and not GPUAccelerator._warning_shown:
            self._print_warning()
            GPUAccelerator._warning_shown = True

    def _init_gpu(self) -> bool:
        """初始化GPU，返回是否可用"""
        if not CUPY_AVAILABLE:
            return False

        try:
            # 测试GPU是否真正可用
            test_array = cp.array([1, 2, 3])
            _ = test_array * 2
            return True
        except Exception:
            return False

    def _print_warning(self):
        """打印GPU不可用警告"""
        warning = """
============================================================
  GPU加速不可用，将使用CPU模式运行
------------------------------------------------------------
  如需启用GPU加速:
    1. 确保安装了NVIDIA显卡驱动
    2. 根据CUDA版本安装CuPy (运行 nvidia-smi 查看CUDA版本):
       - CUDA 13.x: pip install cupy-cuda13x
       - CUDA 12.x: pip install cupy-cuda12x
       - CUDA 11.x: pip install cupy-cuda11x

  当前模式: CPU (性能约为GPU模式的1/5)
============================================================
"""
        print(warning, file=sys.stderr)

    # ==================== 核心加速方法 ====================

    def resize_lanczos(
        self,
        image: Image.Image,
        size: Tuple[int, int]
    ) -> Image.Image:
        """
        GPU/CPU自适应的LANCZOS缩放

        Args:
            image: PIL Image对象
            size: 目标尺寸 (width, height)

        Returns:
            缩放后的PIL Image
        """
        if self.gpu_available:
            return self._resize_gpu(image, size)
        return self._resize_cpu(image, size)

    def alpha_composite(
        self,
        background: Image.Image,
        foreground: Image.Image
    ) -> Image.Image:
        """
        GPU/CPU自适应的Alpha混合

        Args:
            background: 背景图像 (RGBA)
            foreground: 前景图像 (RGBA)

        Returns:
            混合后的PIL Image
        """
        if self.gpu_available:
            return self._composite_gpu(background, foreground)
        return self._composite_cpu(background, foreground)

    def blend_frames(
        self,
        video_frame: np.ndarray,
        overlay: Image.Image
    ) -> np.ndarray:
        """
        GPU/CPU自适应的帧混合

        Args:
            video_frame: 视频帧 (BGR numpy数组)
            overlay: 叠加层 (RGBA PIL Image)

        Returns:
            混合后的numpy数组 (BGR)
        """
        if self.gpu_available:
            return self._blend_gpu(video_frame, overlay)
        return self._blend_cpu(video_frame, overlay)

    # ==================== GPU实现 ====================

    def _resize_gpu(self, image: Image.Image, size: Tuple[int, int]) -> Image.Image:
        """CuPy GPU缩放实现"""
        np_array = np.array(image)
        gpu_array = cp.asarray(np_array)

        h, w = np_array.shape[:2]
        # size是(width, height)，但数组是(height, width)
        scale_y = size[1] / h
        scale_x = size[0] / w

        if len(np_array.shape) == 3:
            resized = gpu_zoom(gpu_array, (scale_y, scale_x, 1), order=3)
        else:
            resized = gpu_zoom(gpu_array, (scale_y, scale_x), order=3)

        # 确保像素值在有效范围内
        resized = cp.clip(resized, 0, 255)
        return Image.fromarray(cp.asnumpy(resized.astype(cp.uint8)))

    def _composite_gpu(self, bg: Image.Image, fg: Image.Image) -> Image.Image:
        """CuPy GPU Alpha混合实现 (Porter-Duff over操作)"""
        bg_array = cp.asarray(np.array(bg).astype(np.float32))
        fg_array = cp.asarray(np.array(fg).astype(np.float32))

        # Porter-Duff over操作
        fg_alpha = fg_array[:, :, 3:4] / 255.0
        bg_alpha = bg_array[:, :, 3:4] / 255.0

        out_alpha = fg_alpha + bg_alpha * (1 - fg_alpha)

        # 避免除零
        safe_alpha = cp.where(out_alpha > 0, out_alpha, 1)

        out_rgb = (fg_array[:, :, :3] * fg_alpha +
                   bg_array[:, :, :3] * bg_alpha * (1 - fg_alpha)) / safe_alpha

        # 将alpha为0的区域RGB设为0
        out_rgb = cp.where(out_alpha > 0, out_rgb, 0)
        out_alpha = out_alpha * 255

        result = cp.concatenate([out_rgb, out_alpha], axis=2)
        result = cp.clip(result, 0, 255)
        return Image.fromarray(cp.asnumpy(result.astype(cp.uint8)))

    def _blend_gpu(self, video_frame: np.ndarray, overlay: Image.Image) -> np.ndarray:
        """CuPy GPU帧混合实现"""
        import cv2

        # BGR -> RGB
        video_rgb = cp.asarray(cv2.cvtColor(video_frame, cv2.COLOR_BGR2RGB).astype(np.float32))
        overlay_array = cp.asarray(np.array(overlay).astype(np.float32))

        alpha = overlay_array[:, :, 3:4] / 255.0
        overlay_rgb = overlay_array[:, :, :3]

        blended = video_rgb * (1 - alpha) + overlay_rgb * alpha
        blended = cp.clip(blended, 0, 255)

        # RGB -> BGR
        result = cp.asnumpy(blended.astype(cp.uint8))
        return cv2.cvtColor(result, cv2.COLOR_RGB2BGR)

    # ==================== CPU回退实现 ====================

    def _resize_cpu(self, image: Image.Image, size: Tuple[int, int]) -> Image.Image:
        """Pillow CPU缩放实现"""
        return image.resize(size, Image.Resampling.LANCZOS)

    def _composite_cpu(self, bg: Image.Image, fg: Image.Image) -> Image.Image:
        """Pillow CPU Alpha混合实现"""
        return Image.alpha_composite(bg, fg)

    def _blend_cpu(self, video_frame: np.ndarray, overlay: Image.Image) -> np.ndarray:
        """NumPy CPU帧混合实现"""
        import cv2

        video_rgb = cv2.cvtColor(video_frame, cv2.COLOR_BGR2RGB).astype(np.float32)
        overlay_array = np.array(overlay).astype(np.float32)

        alpha = overlay_array[:, :, 3:4] / 255.0
        overlay_rgb = overlay_array[:, :, :3]

        blended = video_rgb * (1 - alpha) + overlay_rgb * alpha
        blended = np.clip(blended, 0, 255)

        return cv2.cvtColor(blended.astype(np.uint8), cv2.COLOR_RGB2BGR)

    # ==================== 状态查询 ====================

    @property
    def mode(self) -> str:
        """获取当前运行模式"""
        return "GPU" if self.gpu_available else "CPU"

    def get_status(self) -> dict:
        """获取加速器状态信息"""
        return {
            "gpu_available": self.gpu_available,
            "cupy_available": CUPY_AVAILABLE,
            "mode": self.mode,
        }


# 便捷函数
def create_accelerator(show_warning: bool = True) -> GPUAccelerator:
    """
    创建GPU加速器实例

    Args:
        show_warning: GPU不可用时是否显示警告

    Returns:
        GPUAccelerator: 加速器实例
    """
    return GPUAccelerator(show_warning=show_warning)


if __name__ == "__main__":
    # 测试代码
    print("=" * 50)
    print("GPU Accelerator Test")
    print("=" * 50)

    accelerator = GPUAccelerator(show_warning=True)
    print(f"\nMode: {accelerator.mode}")
    print(f"Status: {accelerator.get_status()}")

    # 测试缩放
    print("\nTesting resize_lanczos...")
    test_img = Image.new('RGBA', (100, 100), (255, 0, 0, 255))
    resized = accelerator.resize_lanczos(test_img, (50, 50))
    print(f"  Input: {test_img.size} -> Output: {resized.size}")

    # 测试Alpha混合
    print("\nTesting alpha_composite...")
    bg = Image.new('RGBA', (100, 100), (255, 0, 0, 255))
    fg = Image.new('RGBA', (100, 100), (0, 255, 0, 128))
    composited = accelerator.alpha_composite(bg, fg)
    print(f"  Composited image size: {composited.size}")

    print("\nTest completed!")
