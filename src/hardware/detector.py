# @Manifest: [Auto-Update req: true] -> 硬件平台检测器
# @IO: IN={系统信息, FFmpeg} OUT={HardwareCapabilities, HardwareDetector类}
# @Role: [Detector] 检测操作系统、GPU、可用编码器、GPU渲染加速能力等硬件信息

"""
硬件检测模块

自动检测当前系统的硬件能力，包括：
- 操作系统平台 (macOS/Windows/Linux)
- CPU 架构 (Apple Silicon/x86_64)
- GPU 厂商和型号
- 可用的硬件视频编码器
- GPU渲染加速能力 (CuPy/NVDEC)
"""

import platform
import subprocess
import re
import shutil
from typing import Optional, List, Tuple

from .capabilities import (
    Platform,
    GPUVendor,
    EncoderType,
    HardwareCapabilities,
)


class HardwareDetector:
    """
    硬件检测器

    提供静态方法检测系统硬件能力，支持 macOS、Windows、Linux。
    """

    @classmethod
    def detect(cls, verbose: bool = False) -> HardwareCapabilities:
        """
        执行完整的硬件检测

        Args:
            verbose: 是否输出详细检测信息

        Returns:
            HardwareCapabilities: 检测结果
        """
        caps = HardwareCapabilities()

        # 1. 检测平台
        caps.platform = cls._detect_platform()
        caps.platform_version = platform.version()
        caps.architecture = platform.machine()

        if verbose:
            print(f"[HW] Platform: {caps.platform.name} ({caps.architecture})")

        # 2. 检测 Apple Silicon
        if caps.platform == Platform.MACOS:
            caps.is_apple_silicon, caps.apple_chip_model = cls._detect_apple_silicon()
            if caps.is_apple_silicon:
                caps.gpu_vendor = GPUVendor.APPLE
                caps.gpu_name = f"Apple {caps.apple_chip_model} GPU"
                caps.metal_available = True
                if verbose:
                    print(f"[HW] Apple Silicon: {caps.apple_chip_model}")

        # 3. 检测 GPU（非 Apple Silicon）
        if caps.gpu_vendor == GPUVendor.UNKNOWN:
            caps.gpu_vendor, caps.gpu_name = cls._detect_gpu(caps.platform)
            if verbose and caps.gpu_name:
                print(f"[HW] GPU: {caps.gpu_name}")

        # 4. 检测 CUDA
        caps.cuda_available = cls._detect_cuda()
        if caps.cuda_available:
            caps.cuda_version = cls._get_cuda_version()
            caps.gpu_memory_total_mb, caps.gpu_memory_free_mb = cls._get_gpu_memory()
            caps.gpu_compute_capability = cls._get_compute_capability()
            if verbose:
                print(f"[HW] CUDA: {caps.cuda_version}")
                print(f"[HW] GPU Memory: {caps.gpu_memory_total_mb} MB (Free: {caps.gpu_memory_free_mb} MB)")

        # 5. 检测 GPU 渲染加速能力 (CuPy/NVDEC)
        caps.cupy_available = cls._detect_cupy()
        caps.nvdec_available = cls._detect_nvdec()
        if verbose:
            print(f"[HW] CuPy (GPU Rendering): {'Available' if caps.cupy_available else 'Not available'}")
            print(f"[HW] NVDEC (GPU Decoding): {'Available' if caps.nvdec_available else 'Not available'}")

        # 6. 检测 FFmpeg 和编码器
        caps.ffmpeg_path, caps.ffmpeg_version = cls._detect_ffmpeg()
        if caps.ffmpeg_path:
            caps.available_encoders = cls._detect_available_encoders(
                caps.platform, caps.gpu_vendor, verbose
            )
        else:
            caps.available_encoders = [EncoderType.LIBX264]
            if verbose:
                print("[HW] Warning: FFmpeg not found, using libx264 only")

        # 7. 选择推荐编码器
        caps.recommended_encoder = caps.best_h264_encoder

        if verbose:
            print(f"[HW] Recommended encoder: {caps.recommended_encoder.display_name}")

        return caps

    @staticmethod
    def _detect_platform() -> Platform:
        """检测操作系统平台"""
        system = platform.system().lower()
        if system == "darwin":
            return Platform.MACOS
        elif system == "windows":
            return Platform.WINDOWS
        elif system == "linux":
            return Platform.LINUX
        return Platform.UNKNOWN

    @staticmethod
    def _detect_apple_silicon() -> Tuple[bool, str]:
        """
        检测是否为 Apple Silicon Mac

        Returns:
            Tuple[bool, str]: (是否为 Apple Silicon, 芯片型号)
        """
        if platform.machine() != "arm64":
            return False, ""

        # 尝试获取具体芯片型号
        try:
            result = subprocess.run(
                ["sysctl", "-n", "machdep.cpu.brand_string"],
                capture_output=True,
                text=True,
                timeout=5
            )
            brand = result.stdout.strip()

            # 解析芯片型号 (M1, M2, M3, M4 等)
            match = re.search(r"Apple (M\d+(?:\s+(?:Pro|Max|Ultra))?)", brand)
            if match:
                return True, match.group(1)

            # 如果没有匹配但是 arm64，仍然是 Apple Silicon
            if "Apple" in brand:
                return True, "M-series"

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass

        # arm64 macOS 默认为 Apple Silicon
        return True, "M-series"

    @classmethod
    def _detect_gpu(cls, plat: Platform) -> Tuple[GPUVendor, str]:
        """
        检测 GPU 厂商和型号

        Args:
            plat: 操作系统平台

        Returns:
            Tuple[GPUVendor, str]: (GPU厂商, GPU名称)
        """
        if plat == Platform.MACOS:
            return cls._detect_gpu_macos()
        elif plat == Platform.WINDOWS:
            return cls._detect_gpu_windows()
        elif plat == Platform.LINUX:
            return cls._detect_gpu_linux()

        return GPUVendor.UNKNOWN, ""

    @staticmethod
    def _detect_gpu_macos() -> Tuple[GPUVendor, str]:
        """检测 macOS GPU"""
        try:
            result = subprocess.run(
                ["system_profiler", "SPDisplaysDataType"],
                capture_output=True,
                text=True,
                timeout=10
            )
            output = result.stdout

            # 查找 GPU 名称
            match = re.search(r"Chipset Model:\s*(.+)", output)
            if match:
                gpu_name = match.group(1).strip()

                if "Apple" in gpu_name or "M1" in gpu_name or "M2" in gpu_name:
                    return GPUVendor.APPLE, gpu_name
                elif "NVIDIA" in gpu_name.upper():
                    return GPUVendor.NVIDIA, gpu_name
                elif "AMD" in gpu_name.upper() or "Radeon" in gpu_name:
                    return GPUVendor.AMD, gpu_name
                elif "Intel" in gpu_name:
                    return GPUVendor.INTEL, gpu_name

                return GPUVendor.UNKNOWN, gpu_name

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass

        return GPUVendor.UNKNOWN, ""

    @staticmethod
    def _detect_gpu_windows() -> Tuple[GPUVendor, str]:
        """检测 Windows GPU"""
        try:
            # 使用 WMIC 查询显卡信息
            result = subprocess.run(
                ["wmic", "path", "win32_VideoController", "get", "name"],
                capture_output=True,
                text=True,
                timeout=10
            )
            output = result.stdout

            # 解析输出
            lines = [l.strip() for l in output.split('\n') if l.strip() and l.strip() != "Name"]
            if lines:
                gpu_name = lines[0]

                if "NVIDIA" in gpu_name.upper():
                    return GPUVendor.NVIDIA, gpu_name
                elif "AMD" in gpu_name.upper() or "Radeon" in gpu_name:
                    return GPUVendor.AMD, gpu_name
                elif "Intel" in gpu_name:
                    return GPUVendor.INTEL, gpu_name

                return GPUVendor.UNKNOWN, gpu_name

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass

        return GPUVendor.UNKNOWN, ""

    @staticmethod
    def _detect_gpu_linux() -> Tuple[GPUVendor, str]:
        """检测 Linux GPU"""
        try:
            # 尝试 lspci
            result = subprocess.run(
                ["lspci"],
                capture_output=True,
                text=True,
                timeout=10
            )
            output = result.stdout.lower()

            # 查找 VGA 或 3D 控制器
            for line in output.split('\n'):
                if 'vga' in line or '3d' in line:
                    if 'nvidia' in line:
                        return GPUVendor.NVIDIA, line.split(':')[-1].strip()
                    elif 'amd' in line or 'radeon' in line:
                        return GPUVendor.AMD, line.split(':')[-1].strip()
                    elif 'intel' in line:
                        return GPUVendor.INTEL, line.split(':')[-1].strip()

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass

        return GPUVendor.UNKNOWN, ""

    @staticmethod
    def _detect_cuda() -> bool:
        """检测 CUDA 是否可用"""
        # 方法1: 检查 nvidia-smi
        if shutil.which("nvidia-smi"):
            try:
                result = subprocess.run(
                    ["nvidia-smi"],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return True
            except (subprocess.TimeoutExpired, Exception):
                pass

        # 方法2: 检查 nvcc
        if shutil.which("nvcc"):
            return True

        return False

    @staticmethod
    def _detect_cupy() -> bool:
        """
        检测 CuPy 是否可用（用于GPU渲染加速）

        Returns:
            bool: CuPy可导入且GPU可访问返回True
        """
        try:
            import cupy as cp
            # 测试GPU是否真正可用
            _ = cp.array([1, 2, 3])
            return True
        except ImportError:
            return False
        except Exception:
            # CuPy已安装但GPU不可用
            return False

    @staticmethod
    def _detect_nvdec() -> bool:
        """
        检测 FFmpeg NVDEC 解码器是否可用

        Returns:
            bool: NVDEC可用返回True
        """
        try:
            result = subprocess.run(
                ['ffmpeg', '-decoders'],
                capture_output=True,
                text=True,
                timeout=5
            )
            # 检查h264_cuvid解码器（NVDEC的H.264解码器）
            return 'h264_cuvid' in result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            return False

    @staticmethod
    def _get_cuda_version() -> str:
        """
        获取 CUDA 版本

        Returns:
            str: CUDA版本号 (如 "12.1")，失败返回空字符串
        """
        try:
            result = subprocess.run(
                ['nvidia-smi'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                # 从nvidia-smi输出中提取CUDA版本
                match = re.search(r'CUDA Version:\s*(\d+\.\d+)', result.stdout)
                if match:
                    return match.group(1)
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass
        return ""

    @staticmethod
    def _get_gpu_memory() -> Tuple[int, int]:
        """
        获取 GPU 显存信息

        Returns:
            Tuple[int, int]: (总显存MB, 可用显存MB)，失败返回(0, 0)
        """
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=memory.total,memory.free',
                 '--format=csv,noheader,nounits'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                parts = result.stdout.strip().split(',')
                if len(parts) >= 2:
                    total = int(parts[0].strip())
                    free = int(parts[1].strip())
                    return total, free
        except (subprocess.TimeoutExpired, FileNotFoundError, ValueError, Exception):
            pass
        return 0, 0

    @staticmethod
    def _get_compute_capability() -> str:
        """
        获取 GPU 计算能力版本

        Returns:
            str: 计算能力版本 (如 "8.6")，失败返回空字符串
        """
        try:
            # 使用nvidia-smi查询计算能力
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=compute_cap',
                 '--format=csv,noheader'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                cap = result.stdout.strip()
                if cap:
                    return cap
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass
        return ""

    @staticmethod
    def _detect_ffmpeg() -> Tuple[str, str]:
        """
        检测 FFmpeg 是否安装

        Returns:
            Tuple[str, str]: (FFmpeg路径, 版本号)
        """
        ffmpeg_path = shutil.which("ffmpeg")
        if not ffmpeg_path:
            return "", ""

        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            # 解析版本号
            match = re.search(r"ffmpeg version (\S+)", result.stdout)
            version = match.group(1) if match else "unknown"
            return ffmpeg_path, version

        except (subprocess.TimeoutExpired, Exception):
            return ffmpeg_path, "unknown"

    @classmethod
    def _detect_available_encoders(
        cls,
        plat: Platform,
        gpu_vendor: GPUVendor,
        verbose: bool = False
    ) -> List[EncoderType]:
        """
        检测 FFmpeg 可用的硬件编码器

        Args:
            plat: 操作系统平台
            gpu_vendor: GPU 厂商
            verbose: 是否输出详细信息

        Returns:
            List[EncoderType]: 可用编码器列表
        """
        available = []

        # 获取 FFmpeg 支持的编码器列表
        try:
            result = subprocess.run(
                ["ffmpeg", "-encoders"],
                capture_output=True,
                text=True,
                timeout=10
            )
            ffmpeg_encoders = result.stdout.lower()
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            return [EncoderType.LIBX264]

        # 检查各编码器
        encoder_checks = [
            (EncoderType.H264_VIDEOTOOLBOX, "h264_videotoolbox", Platform.MACOS),
            (EncoderType.HEVC_VIDEOTOOLBOX, "hevc_videotoolbox", Platform.MACOS),
            (EncoderType.H264_NVENC, "h264_nvenc", None),
            (EncoderType.HEVC_NVENC, "hevc_nvenc", None),
            (EncoderType.H264_QSV, "h264_qsv", None),
            (EncoderType.HEVC_QSV, "hevc_qsv", None),
            (EncoderType.H264_AMF, "h264_amf", None),
            (EncoderType.HEVC_AMF, "hevc_amf", None),
            (EncoderType.LIBX264, "libx264", None),
            (EncoderType.LIBX265, "libx265", None),
        ]

        for encoder_type, encoder_name, required_platform in encoder_checks:
            # 检查平台限制
            if required_platform and plat != required_platform:
                continue

            # 检查 FFmpeg 是否支持
            if encoder_name in ffmpeg_encoders:
                # 对于硬件编码器，进一步验证是否真正可用
                if encoder_type.is_hardware_accelerated:
                    if cls._verify_encoder_available(encoder_name, verbose):
                        available.append(encoder_type)
                        if verbose:
                            print(f"[HW] Encoder available: {encoder_type.display_name}")
                else:
                    available.append(encoder_type)

        return available if available else [EncoderType.LIBX264]

    @staticmethod
    def _verify_encoder_available(encoder_name: str, verbose: bool = False) -> bool:
        """
        验证编码器是否真正可用（尝试初始化）

        Args:
            encoder_name: 编码器名称
            verbose: 是否输出详细信息

        Returns:
            bool: 编码器是否可用
        """
        try:
            # 尝试用该编码器编码一个测试帧
            result = subprocess.run(
                [
                    "ffmpeg",
                    "-f", "lavfi",
                    "-i", "nullsrc=s=64x64:d=0.1",
                    "-c:v", encoder_name,
                    "-f", "null",
                    "-"
                ],
                capture_output=True,
                timeout=10
            )
            return result.returncode == 0

        except (subprocess.TimeoutExpired, Exception) as e:
            if verbose:
                print(f"[HW] Encoder {encoder_name} verification failed: {e}")
            return False


def get_hardware_info(verbose: bool = True) -> HardwareCapabilities:
    """
    便捷函数：获取硬件信息

    Args:
        verbose: 是否输出详细信息

    Returns:
        HardwareCapabilities: 硬件能力信息
    """
    return HardwareDetector.detect(verbose=verbose)


if __name__ == "__main__":
    # 测试硬件检测
    print("=" * 50)
    print("Hardware Detection Test")
    print("=" * 50)

    caps = get_hardware_info(verbose=True)

    print("\n" + "=" * 50)
    print("Summary:")
    print("=" * 50)
    print(caps)

    print("\n" + "=" * 50)
    print("Available Encoders:")
    print("=" * 50)
    for enc in caps.available_encoders:
        hw = " (Hardware)" if enc.is_hardware_accelerated else " (Software)"
        rec = " <- Recommended" if enc == caps.recommended_encoder else ""
        print(f"  - {enc.display_name}{hw}{rec}")
