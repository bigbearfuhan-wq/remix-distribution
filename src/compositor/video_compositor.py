# @Manifest: [Auto-Update req: true] -> 视频合成器
# @IO: IN={原始视频, WordToken列表, 动画曲线, 渲染器, FontManager, FontConfig, HardwareConfig} OUT={合成视频, VideoCompositor类}
# @Role: [Compositor] 逐帧读取视频，叠加字幕图层，Alpha混合后输出，集成字体管理、硬件编码和GPU渲染加速

import cv2
import numpy as np
import subprocess
import sys
import os
from PIL import Image
from typing import List, Tuple, Optional
from tqdm import tqdm

from ..parser import WordToken, parse_srt, tokenize_words, get_active_words
from ..physics import AnimationCurve
from ..renderer import TextRenderer, FrameBuffer

# 导入硬件加速模块
try:
    from ..hardware import (
        HardwareDetector,
        HardwareCapabilities,
        EncoderType,
        build_ffmpeg_encode_command,
        get_encoder_display_info,
        GPUAccelerator,
        CUPY_AVAILABLE,
    )
    HARDWARE_MODULE_AVAILABLE = True
except ImportError:
    HARDWARE_MODULE_AVAILABLE = False
    HardwareDetector = None
    HardwareCapabilities = None
    EncoderType = None
    GPUAccelerator = None
    CUPY_AVAILABLE = False

# 导入字体管理模块
try:
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, project_root)
    from src.fonts import FontManager
    from config import FontConfig, HardwareConfig
except ImportError:
    FontManager = None
    FontConfig = None
    HardwareConfig = None


class VideoCompositor:
    """
    视频合成器

    功能：
        1. 读取原始视频流
        2. 逐帧渲染字幕图层
        3. Alpha混合字幕到视频
        4. 输出合成视频
    """

    def __init__(
        self,
        input_video_path: str,
        output_video_path: str,
        word_tokens: List[WordToken],
        animation_curve: AnimationCurve,
        renderer: TextRenderer,
        base_y_position: int = 1500,
        word_spacing: int = 20,
        use_hardware_accel: bool = True,
        preferred_encoder: str = "auto",
        encoding_quality: str = "high",
        use_gpu_rendering: bool = True,
        gpu_accelerator: Optional['GPUAccelerator'] = None
    ):
        """
        初始化视频合成器

        Args:
            input_video_path: 输入视频路径
            output_video_path: 输出视频路径
            word_tokens: 单词时间戳列表
            animation_curve: 动画曲线生成器
            renderer: 文字渲染器
            base_y_position: 字幕基准Y坐标
            word_spacing: 单词间距
            use_hardware_accel: 是否启用硬件编码加速
            preferred_encoder: 首选编码器 (auto/videotoolbox/nvenc/qsv/amf/libx264)
            encoding_quality: 编码质量 (low/medium/high/ultra)
            use_gpu_rendering: 是否启用GPU渲染加速 (CuPy)
            gpu_accelerator: 可选的GPU加速器实例（如果不提供则自动创建）
        """
        self.input_video_path = input_video_path
        self.output_video_path = output_video_path
        self.word_tokens = word_tokens
        self.animation_curve = animation_curve
        self.renderer = renderer
        self.base_y_position = base_y_position
        self.word_spacing = word_spacing

        # 硬件编码设置
        self.use_hardware_accel = use_hardware_accel
        self.preferred_encoder = preferred_encoder
        self.encoding_quality = encoding_quality
        self.selected_encoder: Optional[EncoderType] = None
        self.hardware_caps: Optional[HardwareCapabilities] = None

        # GPU渲染加速设置
        self.use_gpu_rendering = use_gpu_rendering
        if gpu_accelerator is not None:
            self.gpu_accelerator = gpu_accelerator
        elif use_gpu_rendering and GPUAccelerator is not None:
            self.gpu_accelerator = GPUAccelerator(show_warning=True)
        else:
            self.gpu_accelerator = None

        # 视频属性
        self.video_cap: Optional[cv2.VideoCapture] = None
        self.video_writer: Optional[cv2.VideoWriter] = None
        self.ffmpeg_process: Optional[subprocess.Popen] = None
        self.fps: float = 0
        self.width: int = 0
        self.height: int = 0
        self.total_frames: int = 0

    def open_video(self):
        """打开输入视频并获取元数据"""
        self.video_cap = cv2.VideoCapture(self.input_video_path)

        if not self.video_cap.isOpened():
            raise ValueError(f"Failed to open video: {self.input_video_path}")

        self.fps = self.video_cap.get(cv2.CAP_PROP_FPS)
        self.width = int(self.video_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.video_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.total_frames = int(self.video_cap.get(cv2.CAP_PROP_FRAME_COUNT))

        print(f"Video Info: {self.width}x{self.height} @ {self.fps:.2f} fps, {self.total_frames} frames")

    def _detect_and_select_encoder(self) -> EncoderType:
        """
        检测硬件并选择最佳编码器

        Returns:
            EncoderType: 选择的编码器类型
        """
        # 如果硬件模块不可用或禁用硬件加速，使用 libx264
        if not HARDWARE_MODULE_AVAILABLE or not self.use_hardware_accel:
            return EncoderType.LIBX264 if EncoderType else None

        # 检测硬件能力
        self.hardware_caps = HardwareDetector.detect(verbose=False)

        # 如果指定了编码器，尝试使用指定的
        if self.preferred_encoder != "auto":
            encoder_map = {
                "videotoolbox": EncoderType.H264_VIDEOTOOLBOX,
                "nvenc": EncoderType.H264_NVENC,
                "qsv": EncoderType.H264_QSV,
                "amf": EncoderType.H264_AMF,
                "libx264": EncoderType.LIBX264,
            }
            preferred = encoder_map.get(self.preferred_encoder)
            if preferred and preferred in self.hardware_caps.available_encoders:
                return preferred
            # 指定的编码器不可用，回退到自动选择
            print(f"Warning: Preferred encoder '{self.preferred_encoder}' not available, using auto-detection")

        # 自动选择最佳编码器
        return self.hardware_caps.best_h264_encoder

    def create_ffmpeg_writer(self):
        """使用 FFmpeg 管道创建视频写入器（支持硬件加速）"""

        # 选择编码器
        self.selected_encoder = self._detect_and_select_encoder()

        # 如果硬件模块可用，使用优化的命令构建
        if HARDWARE_MODULE_AVAILABLE and self.selected_encoder:
            ffmpeg_cmd = build_ffmpeg_encode_command(
                input_path="",  # 使用管道输入
                output_path=self.output_video_path,
                encoder_type=self.selected_encoder,
                width=self.width,
                height=self.height,
                fps=self.fps,
                quality=self.encoding_quality,
                preset="medium",
                use_pipe_input=True
            )

            # 显示编码器信息
            encoder_info = get_encoder_display_info(self.selected_encoder)
            is_hw = self.selected_encoder.is_hardware_accelerated
            hw_status = "Hardware Accelerated" if is_hw else "CPU Software"

            print(f"Encoder: {encoder_info}")
            if is_hw and self.hardware_caps:
                if self.hardware_caps.is_apple_silicon:
                    print(f"Hardware: Apple {self.hardware_caps.apple_chip_model}")
                elif self.hardware_caps.gpu_name:
                    print(f"Hardware: {self.hardware_caps.gpu_name}")
        else:
            # 回退到原始 libx264 命令
            ffmpeg_cmd = [
                'ffmpeg',
                '-y',
                '-f', 'rawvideo',
                '-vcodec', 'rawvideo',
                '-s', f'{self.width}x{self.height}',
                '-pix_fmt', 'bgr24',
                '-r', str(self.fps),
                '-i', '-',
                '-c:v', 'libx264',
                '-preset', 'medium',
                '-crf', '23',
                '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart',
                self.output_video_path
            ]
            print("Encoder: libx264 H.264 (CPU Software)")

        self.ffmpeg_process = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=10**8
        )

    def write_frame_to_ffmpeg(self, frame: np.ndarray):
        """写入一帧到 FFmpeg 管道"""
        try:
            self.ffmpeg_process.stdin.write(frame.tobytes())
        except BrokenPipeError:
            # FFmpeg 进程可能已终止
            stderr_output = self.ffmpeg_process.stderr.read()
            raise RuntimeError(f"FFmpeg error: {stderr_output.decode()}")

    def close_ffmpeg_writer(self):
        """关闭 FFmpeg 进程"""
        if self.ffmpeg_process:
            # 关闭 stdin 发送 EOF 信号
            self.ffmpeg_process.stdin.close()

            # 读取 stderr 避免管道阻塞（关键！）
            stderr_output = self.ffmpeg_process.stderr.read()

            # 等待进程结束
            return_code = self.ffmpeg_process.wait()

            # 检查返回码
            if return_code != 0:
                print(f"\nWarning: FFmpeg exited with code {return_code}")
                if stderr_output:
                    # 只显示最后 500 字符的错误信息
                    error_msg = stderr_output.decode('utf-8', errors='replace')[-500:]
                    print(f"FFmpeg stderr: {error_msg}")
            else:
                print(f"\nFFmpeg encoding completed successfully")

    def get_current_time(self, frame_index: int) -> float:
        """
        计算当前帧的时间戳

        Args:
            frame_index: 帧索引（从0开始）

        Returns:
            float: 时间戳（秒）
        """
        return frame_index / self.fps

    def render_subtitle_layer(self, current_time: float) -> Image.Image:
        """
        渲染当前时间的字幕图层

        Args:
            current_time: 当前时间（秒）

        Returns:
            Image.Image: RGBA字幕图层

        Algorithm:
            1. 查询当前时间活跃的单词
            2. 为每个单词计算缩放值
            3. 水平排列所有单词
            4. 返回合成的字幕图层
        """
        # 获取活跃单词
        active_words = get_active_words(self.word_tokens, current_time)

        if not active_words:
            # 没有活跃单词，返回透明图层
            return Image.new('RGBA', (self.width, self.height), (0, 0, 0, 0))

        # 计算每个单词的缩放值
        words_with_scale = []
        for word_token in active_words:
            scale = self.animation_curve.get_scale_at_time(
                word_id=word_token.origin_index,
                start_time=word_token.start_time,
                end_time=word_token.end_time,
                current_time=current_time,
                fps=int(self.fps)
            )
            words_with_scale.append((word_token.word, scale))

        # 创建帧缓冲（传递GPU加速器）
        buffer = FrameBuffer(
            canvas_size=(self.width, self.height),
            renderer=self.renderer,
            gpu_accelerator=self.gpu_accelerator
        )

        # 计算单词总宽度（用于水平居中）
        total_width = 0
        word_widths = []

        for word, scale in words_with_scale:
            if scale <= 0.0:
                word_widths.append(0)
                continue

            img, (w, h) = self.renderer.render_word_simple(word, scale)
            word_widths.append(w)
            total_width += w

        # 加上间距
        if len(words_with_scale) > 1:
            total_width += self.word_spacing * (len(words_with_scale) - 1)

        # 计算起始X坐标（居中）
        start_x = (self.width - total_width) // 2
        current_x = start_x

        # 渲染每个单词
        for (word, scale), width in zip(words_with_scale, word_widths):
            if scale > 0.0 and width > 0:
                position = (current_x + width // 2, self.base_y_position)
                buffer.add_word(word, scale, position)
                current_x += width + self.word_spacing

        return buffer.get_frame()

    def alpha_blend(self, video_frame: np.ndarray, subtitle_layer: Image.Image) -> np.ndarray:
        """
        Alpha混合视频帧和字幕图层

        Args:
            video_frame: 视频帧 (BGR, uint8)
            subtitle_layer: 字幕图层 (RGBA, PIL Image)

        Returns:
            np.ndarray: 合成后的帧 (BGR, uint8)

        Algorithm:
            result = video_frame * (1 - alpha) + subtitle_rgb * alpha

        Note:
            如果GPU加速器可用，使用CuPy进行GPU加速混合
        """
        # 使用GPU加速器（如果可用）
        if self.gpu_accelerator is not None:
            return self.gpu_accelerator.blend_frames(video_frame, subtitle_layer)

        # CPU回退实现
        # 将字幕图层转换为NumPy数组
        subtitle_array = np.array(subtitle_layer)  # (H, W, 4) RGBA

        # 提取RGB和Alpha通道
        subtitle_rgb = subtitle_array[:, :, :3]  # (H, W, 3)
        subtitle_alpha = subtitle_array[:, :, 3] / 255.0  # (H, W) 归一化到 [0, 1]

        # 扩展Alpha到3通道
        alpha_mask = np.stack([subtitle_alpha] * 3, axis=2)  # (H, W, 3)

        # 将BGR转换为RGB
        video_frame_rgb = cv2.cvtColor(video_frame, cv2.COLOR_BGR2RGB)

        # Alpha混合
        blended = video_frame_rgb * (1 - alpha_mask) + subtitle_rgb * alpha_mask

        # 转换回BGR并确保uint8类型
        blended_bgr = cv2.cvtColor(blended.astype(np.uint8), cv2.COLOR_RGB2BGR)

        return blended_bgr

    def composite(self, show_progress: bool = True):
        """
        执行视频合成

        Args:
            show_progress: 是否显示进度条
        """
        self.open_video()
        self.create_ffmpeg_writer()  # 使用 FFmpeg 管道

        # 创建进度条
        pbar = tqdm(total=self.total_frames, desc="Compositing", disable=not show_progress)

        frame_index = 0

        while True:
            # 读取视频帧
            ret, frame = self.video_cap.read()

            if not ret:
                break

            # 计算当前时间
            current_time = self.get_current_time(frame_index)

            # 渲染字幕图层
            subtitle_layer = self.render_subtitle_layer(current_time)

            # Alpha混合
            composited_frame = self.alpha_blend(frame, subtitle_layer)

            # 写入到 FFmpeg 管道
            self.write_frame_to_ffmpeg(composited_frame)

            frame_index += 1
            pbar.update(1)

        pbar.close()

        # 释放资源
        self.video_cap.release()
        self.close_ffmpeg_writer()  # 关闭 FFmpeg 进程

        print(f"\nComposite complete! Output saved to: {self.output_video_path}")

    def __enter__(self):
        """支持上下文管理器"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """自动释放资源"""
        if self.video_cap is not None:
            self.video_cap.release()
        if self.video_writer is not None:
            self.video_writer.release()
        if self.ffmpeg_process is not None:
            self.close_ffmpeg_writer()


def composite_video(
    input_video_path: str,
    input_srt_path: str,
    output_video_path: str,
    stiffness: float = 300.0,
    damping: float = 20.0,
    mass: float = 1.0,
    font_size: int = 60,
    font_color: Tuple[int, int, int, int] = (255, 255, 255, 255),
    stroke_width: int = 2,
    base_y_position: int = 1500,
    show_progress: bool = True,
    # 字体管理参数
    font_family: str = "Montserrat",
    font_weight: int = 900,
    font_italic: bool = False,
    font_auto_download: bool = True,
    # 硬件加速参数
    use_hardware_accel: bool = True,
    preferred_encoder: str = "auto",
    encoding_quality: str = "high",
    # GPU渲染参数
    use_gpu_rendering: bool = True
):
    """
    快捷函数：一站式视频合成

    Args:
        input_video_path: 输入视频路径
        input_srt_path: 输入SRT字幕路径
        output_video_path: 输出视频路径
        stiffness: 弹簧刚度
        damping: 阻尼系数
        mass: 质量
        font_size: 字体大小
        font_color: 字体颜色 (RGBA)
        stroke_width: 描边宽度
        base_y_position: 字幕Y坐标
        show_progress: 是否显示进度条
        font_family: 字体家族名称
        font_weight: 字体粗细 (100-900)
        font_italic: 是否为斜体
        font_auto_download: 是否自动下载缺失的字体
        use_hardware_accel: 是否启用硬件编码加速 (默认 True)
        preferred_encoder: 首选编码器 (auto/videotoolbox/nvenc/qsv/amf/libx264)
        encoding_quality: 编码质量 (low/medium/high/ultra)
        use_gpu_rendering: 是否启用GPU渲染加速 (CuPy, 默认 True)

    Example:
        >>> composite_video(
        ...     "input.mp4",
        ...     "subtitle.srt",
        ...     "output.mp4",
        ...     stiffness=300,
        ...     damping=20,
        ...     font_family="Montserrat",
        ...     font_weight=900,
        ...     font_italic=True,
        ...     use_hardware_accel=True  # 自动使用硬件加速
        ... )
    """
    print("Step 1/4: Parsing SRT file...")
    # 解析SRT
    entries = parse_srt(input_srt_path)
    word_tokens = tokenize_words(entries)
    print(f"Parsed {len(entries)} subtitle entries, {len(word_tokens)} words")

    print("Step 2/4: Creating animation curves...")
    # 创建动画曲线
    animation_curve = AnimationCurve(stiffness, damping, mass)

    print("Step 3/4: Initializing renderer...")
    # 创建渲染器
    # 获取视频尺寸
    cap = cv2.VideoCapture(input_video_path)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    # 创建字体管理器和配置（如果可用）
    font_manager = None
    font_config = None

    if FontManager is not None and FontConfig is not None:
        # 使用高级字体管理（自动检测路径，支持打包环境）
        font_manager = FontManager()
        font_config = FontConfig(
            family=font_family,
            weight=font_weight,
            italic=font_italic,
            size=font_size,
            color=font_color,
            auto_download=font_auto_download
        )

        renderer = TextRenderer(
            font_manager=font_manager,
            font_config=font_config,
            stroke_width=stroke_width,
            canvas_size=(width, height)
        )
    else:
        # 回退到传统方式（向后兼容）
        renderer = TextRenderer(
            font_size=font_size,
            font_color=font_color,
            font_family=font_family,
            stroke_width=stroke_width,
            canvas_size=(width, height)
        )

    print("Step 4/4: Compositing video...")
    # 创建合成器并执行
    compositor = VideoCompositor(
        input_video_path=input_video_path,
        output_video_path=output_video_path,
        word_tokens=word_tokens,
        animation_curve=animation_curve,
        renderer=renderer,
        base_y_position=base_y_position,
        use_hardware_accel=use_hardware_accel,
        preferred_encoder=preferred_encoder,
        encoding_quality=encoding_quality,
        use_gpu_rendering=use_gpu_rendering
    )

    compositor.composite(show_progress=show_progress)


if __name__ == "__main__":
    # 测试代码
    import sys

    if len(sys.argv) < 4:
        print("Usage: python video_compositor.py <input_video> <input_srt> <output_video>")
        sys.exit(1)

    input_video = sys.argv[1]
    input_srt = sys.argv[2]
    output_video = sys.argv[3]

    composite_video(input_video, input_srt, output_video)
