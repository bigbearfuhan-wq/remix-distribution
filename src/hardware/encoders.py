# @Manifest: [Auto-Update req: true] -> FFmpeg 编码器配置模块
# @IO: IN={EncoderType, 视频参数} OUT={FFmpeg命令参数列表, EncoderConfig类}
# @Role: [Config] 管理各硬件编码器的 FFmpeg 参数配置

"""
FFmpeg 编码器配置模块

为不同的硬件编码器提供优化的 FFmpeg 参数配置。
支持 H.264 和 HEVC 编码。
"""

from dataclasses import dataclass
from typing import List, Optional

from .capabilities import EncoderType


@dataclass
class EncoderConfig:
    """
    编码器配置

    包含编码器的 FFmpeg 参数和质量设置。
    """
    encoder_type: EncoderType
    codec_args: List[str]       # 编码器特定参数
    quality_args: List[str]     # 质量控制参数
    pixel_format: str = "yuv420p"
    extra_args: List[str] = None

    def __post_init__(self):
        if self.extra_args is None:
            self.extra_args = []

    def get_ffmpeg_args(self) -> List[str]:
        """获取完整的 FFmpeg 编码参数"""
        args = ["-c:v", self.encoder_type.value]
        args.extend(self.codec_args)
        args.extend(self.quality_args)
        args.extend(["-pix_fmt", self.pixel_format])
        args.extend(self.extra_args)
        return args


class EncoderConfigFactory:
    """
    编码器配置工厂

    为不同编码器创建优化的配置。
    """

    # 质量预设映射 (0-100, 数值越高质量越好)
    QUALITY_PRESETS = {
        "low": 35,      # 快速预览
        "medium": 50,   # 平衡
        "high": 65,     # 高质量
        "ultra": 80,    # 最高质量
    }

    @classmethod
    def create(
        cls,
        encoder_type: EncoderType,
        quality: str = "high",
        preset: str = "medium"
    ) -> EncoderConfig:
        """
        创建编码器配置

        Args:
            encoder_type: 编码器类型
            quality: 质量预设 (low/medium/high/ultra)
            preset: 速度预设 (对支持的编码器)

        Returns:
            EncoderConfig: 编码器配置
        """
        quality_value = cls.QUALITY_PRESETS.get(quality, 50)

        if encoder_type == EncoderType.H264_VIDEOTOOLBOX:
            return cls._create_videotoolbox_config(quality_value, is_hevc=False)
        elif encoder_type == EncoderType.HEVC_VIDEOTOOLBOX:
            return cls._create_videotoolbox_config(quality_value, is_hevc=True)
        elif encoder_type == EncoderType.H264_NVENC:
            return cls._create_nvenc_config(quality_value, preset, is_hevc=False)
        elif encoder_type == EncoderType.HEVC_NVENC:
            return cls._create_nvenc_config(quality_value, preset, is_hevc=True)
        elif encoder_type == EncoderType.H264_QSV:
            return cls._create_qsv_config(quality_value, preset, is_hevc=False)
        elif encoder_type == EncoderType.HEVC_QSV:
            return cls._create_qsv_config(quality_value, preset, is_hevc=True)
        elif encoder_type == EncoderType.H264_AMF:
            return cls._create_amf_config(quality_value, preset, is_hevc=False)
        elif encoder_type == EncoderType.HEVC_AMF:
            return cls._create_amf_config(quality_value, preset, is_hevc=True)
        elif encoder_type == EncoderType.LIBX265:
            return cls._create_libx265_config(quality_value, preset)
        else:
            # 默认 libx264
            return cls._create_libx264_config(quality_value, preset)

    @staticmethod
    def _create_videotoolbox_config(quality: int, is_hevc: bool = False) -> EncoderConfig:
        """
        创建 Apple VideoToolbox 配置

        VideoToolbox 使用 -q:v 参数 (1-100, 数值越高质量越好)
        """
        encoder = EncoderType.HEVC_VIDEOTOOLBOX if is_hevc else EncoderType.H264_VIDEOTOOLBOX

        return EncoderConfig(
            encoder_type=encoder,
            codec_args=[
                "-profile:v", "high" if not is_hevc else "main",
                "-allow_sw", "1",  # 允许软件回退以提高兼容性
            ],
            quality_args=[
                "-q:v", str(quality),
            ],
            extra_args=[
                "-tag:v", "hvc1" if is_hevc else "avc1",
                "-movflags", "+faststart",  # 确保 moov atom 在文件开头
            ]
        )

    @staticmethod
    def _create_nvenc_config(quality: int, preset: str, is_hevc: bool = False) -> EncoderConfig:
        """
        创建 NVIDIA NVENC 配置

        NVENC 使用 -cq 参数 (0-51, 数值越低质量越好)
        """
        encoder = EncoderType.HEVC_NVENC if is_hevc else EncoderType.H264_NVENC

        # 转换质量值 (100 -> 0, 0 -> 51)
        cq_value = int(51 - (quality / 100 * 51))

        # 预设映射
        nvenc_presets = {
            "fast": "p1",
            "medium": "p4",
            "slow": "p7",
        }
        nvenc_preset = nvenc_presets.get(preset, "p4")

        return EncoderConfig(
            encoder_type=encoder,
            codec_args=[
                "-preset", nvenc_preset,
                "-rc", "vbr",
                "-profile:v", "high" if not is_hevc else "main",
            ],
            quality_args=[
                "-cq", str(cq_value),
            ],
            extra_args=[
                "-spatial-aq", "1",
                "-temporal-aq", "1",
                "-movflags", "+faststart",
            ]
        )

    @staticmethod
    def _create_qsv_config(quality: int, preset: str, is_hevc: bool = False) -> EncoderConfig:
        """
        创建 Intel Quick Sync 配置

        QSV 使用 -global_quality 参数 (1-51, 数值越低质量越好)
        """
        encoder = EncoderType.HEVC_QSV if is_hevc else EncoderType.H264_QSV

        # 转换质量值
        global_quality = int(51 - (quality / 100 * 50))

        # 预设映射
        qsv_presets = {
            "fast": "veryfast",
            "medium": "medium",
            "slow": "veryslow",
        }
        qsv_preset = qsv_presets.get(preset, "medium")

        return EncoderConfig(
            encoder_type=encoder,
            codec_args=[
                "-preset", qsv_preset,
                "-profile:v", "high" if not is_hevc else "main",
            ],
            quality_args=[
                "-global_quality", str(global_quality),
            ],
            extra_args=[
                "-movflags", "+faststart",
            ]
        )

    @staticmethod
    def _create_amf_config(quality: int, preset: str, is_hevc: bool = False) -> EncoderConfig:
        """
        创建 AMD AMF 配置

        AMF 使用 -qp 参数 (0-51, 数值越低质量越好)
        """
        encoder = EncoderType.HEVC_AMF if is_hevc else EncoderType.H264_AMF

        # 转换质量值
        qp_value = int(51 - (quality / 100 * 51))

        # 质量预设
        amf_quality = {
            "fast": "speed",
            "medium": "balanced",
            "slow": "quality",
        }

        return EncoderConfig(
            encoder_type=encoder,
            codec_args=[
                "-quality", amf_quality.get(preset, "balanced"),
                "-rc", "cqp",
                "-profile:v", "high" if not is_hevc else "main",
            ],
            quality_args=[
                "-qp", str(qp_value),
            ],
            extra_args=[
                "-movflags", "+faststart",
            ]
        )

    @staticmethod
    def _create_libx264_config(quality: int, preset: str) -> EncoderConfig:
        """
        创建 libx264 软件编码配置

        使用 -crf 参数 (0-51, 数值越低质量越好)
        """
        # 转换质量值
        crf_value = int(51 - (quality / 100 * 33))  # 范围约 18-51

        return EncoderConfig(
            encoder_type=EncoderType.LIBX264,
            codec_args=[
                "-preset", preset,
                "-profile:v", "high",
            ],
            quality_args=[
                "-crf", str(crf_value),
            ],
            extra_args=[
                "-movflags", "+faststart",
            ]
        )

    @staticmethod
    def _create_libx265_config(quality: int, preset: str) -> EncoderConfig:
        """
        创建 libx265 软件编码配置

        使用 -crf 参数 (0-51, 数值越低质量越好)
        """
        # 转换质量值
        crf_value = int(51 - (quality / 100 * 33))

        return EncoderConfig(
            encoder_type=EncoderType.LIBX265,
            codec_args=[
                "-preset", preset,
            ],
            quality_args=[
                "-crf", str(crf_value),
            ],
            extra_args=[
                "-tag:v", "hvc1",
                "-movflags", "+faststart",
            ]
        )


def build_ffmpeg_encode_command(
    input_path: str,
    output_path: str,
    encoder_type: EncoderType,
    width: int,
    height: int,
    fps: float,
    quality: str = "high",
    preset: str = "medium",
    use_pipe_input: bool = True
) -> List[str]:
    """
    构建完整的 FFmpeg 编码命令

    Args:
        input_path: 输入路径（如果 use_pipe_input=True 则忽略）
        output_path: 输出路径
        encoder_type: 编码器类型
        width: 视频宽度
        height: 视频高度
        fps: 帧率
        quality: 质量预设
        preset: 速度预设
        use_pipe_input: 是否使用管道输入

    Returns:
        List[str]: FFmpeg 命令参数列表
    """
    config = EncoderConfigFactory.create(encoder_type, quality, preset)

    cmd = ["ffmpeg", "-y"]

    # 输入参数
    if use_pipe_input:
        cmd.extend([
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "bgr24",
            "-r", str(fps),
            "-i", "-",
        ])
    else:
        cmd.extend(["-i", input_path])

    # 编码参数
    cmd.extend(config.get_ffmpeg_args())

    # 输出
    cmd.append(output_path)

    return cmd


def get_encoder_display_info(encoder_type: EncoderType) -> str:
    """
    获取编码器的显示信息

    Args:
        encoder_type: 编码器类型

    Returns:
        str: 友好的显示信息
    """
    info = {
        EncoderType.H264_VIDEOTOOLBOX: "Apple VideoToolbox H.264 (Hardware Accelerated)",
        EncoderType.HEVC_VIDEOTOOLBOX: "Apple VideoToolbox HEVC (Hardware Accelerated)",
        EncoderType.H264_NVENC: "NVIDIA NVENC H.264 (Hardware Accelerated)",
        EncoderType.HEVC_NVENC: "NVIDIA NVENC HEVC (Hardware Accelerated)",
        EncoderType.H264_QSV: "Intel Quick Sync H.264 (Hardware Accelerated)",
        EncoderType.HEVC_QSV: "Intel Quick Sync HEVC (Hardware Accelerated)",
        EncoderType.H264_AMF: "AMD AMF H.264 (Hardware Accelerated)",
        EncoderType.HEVC_AMF: "AMD AMF HEVC (Hardware Accelerated)",
        EncoderType.LIBX264: "libx264 H.264 (CPU Software)",
        EncoderType.LIBX265: "libx265 HEVC (CPU Software)",
    }
    return info.get(encoder_type, encoder_type.value)
