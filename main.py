#!/usr/bin/env python3
# @Manifest: [Auto-Update req: true] -> CLI命令行入口
# @IO: IN={命令行参数} OUT={合成视频, main()}
# @Role: [CLI] 解析命令行参数，调用视频合成器，提供用户界面和硬件信息查询

import argparse
import os
import sys
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.compositor import composite_video
from config import AnimationConfig, RenderConfig, VideoConfig, FontConfig, HardwareConfig

# 导入硬件检测模块（可选）
try:
    from src.hardware import HardwareDetector, get_hardware_info
    HARDWARE_AVAILABLE = True
except ImportError:
    HARDWARE_AVAILABLE = False


def parse_color(color_str: str) -> tuple:
    """
    解析颜色字符串

    Args:
        color_str: 颜色名称或十六进制值

    Returns:
        tuple: RGBA颜色

    Example:
        >>> parse_color("white")
        (255, 255, 255, 255)
        >>> parse_color("#FF0000")
        (255, 0, 0, 255)
    """
    color_map = {
        'white': (255, 255, 255, 255),
        'black': (0, 0, 0, 255),
        'red': (255, 0, 0, 255),
        'green': (0, 255, 0, 255),
        'blue': (0, 0, 255, 255),
        'yellow': (255, 255, 0, 255),
        'cyan': (0, 255, 255, 255),
        'magenta': (255, 0, 255, 255),
    }

    # 尝试颜色名称
    if color_str.lower() in color_map:
        return color_map[color_str.lower()]

    # 尝试十六进制
    if color_str.startswith('#'):
        hex_str = color_str.lstrip('#')
        if len(hex_str) == 6:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            return (r, g, b, 255)

    # 默认白色
    print(f"Warning: Invalid color '{color_str}', using white")
    return (255, 255, 255, 255)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='Kinetic Typography Subtitle Compositor - 带物理弹性动画的字幕合成工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 基本使用（使用默认Montserrat Black 900 Italic字体）
  python main.py --video 素材视频.mp4 --srt 素材字幕.srt --font-italic

  # 自定义物理参数
  python main.py --video input.mp4 --srt subtitle.srt \\
    --stiffness 250 --damping 15 --mass 1.2 --font-italic

  # 自定义字体样式（保留旧参数兼容性）
  python main.py --video input.mp4 --srt subtitle.srt \\
    --font-size 70 --font-color yellow --stroke-width 3

  # 使用高级字体参数
  python main.py --video input.mp4 --srt subtitle.srt \\
    --font-family Montserrat --font-weight 900 --font-italic \\
    --font-size 60 --font-color white

  # 完整自定义
  python main.py --video input.mp4 --srt subtitle.srt \\
    --output output/custom.mp4 \\
    --stiffness 300 --damping 20 --mass 1.0 \\
    --font-family Montserrat --font-weight 900 --font-italic \\
    --font-size 60 --font-color white --stroke-width 2 \\
    --position-y 1600
        """
    )

    # 输入参数（当使用 --hw-info 时不需要）
    parser.add_argument(
        '--video',
        help='输入视频文件路径'
    )

    parser.add_argument(
        '--srt',
        help='SRT字幕文件路径'
    )

    # 输出参数
    parser.add_argument(
        '--output',
        default='output/result.mp4',
        help='输出视频文件路径 (默认: output/result.mp4)'
    )

    # 物理参数
    physics_group = parser.add_argument_group('物理动画参数')
    physics_group.add_argument(
        '--stiffness',
        type=float,
        default=300.0,
        help='弹簧刚度 (200-500，默认: 300)'
    )

    physics_group.add_argument(
        '--damping',
        type=float,
        default=20.0,
        help='阻尼系数 (15-30，默认: 20)'
    )

    physics_group.add_argument(
        '--mass',
        type=float,
        default=1.0,
        help='质量 (0.5-2.0，默认: 1.0)'
    )

    # 渲染参数
    render_group = parser.add_argument_group('渲染样式参数')
    render_group.add_argument(
        '--font-size',
        type=int,
        default=160,
        help='字体大小 (默认: 160)'
    )

    render_group.add_argument(
        '--font-color',
        type=str,
        default='white',
        help='字体颜色 (white/black/red等或#RRGGBB，默认: white)'
    )

    render_group.add_argument(
        '--stroke-width',
        type=int,
        default=2,
        help='描边宽度 (默认: 2)'
    )

    render_group.add_argument(
        '--position-y',
        type=int,
        default=960,
        help='字幕Y坐标 (默认: 960，垂直居中于1080x1920竖屏)'
    )

    # 字体参数
    font_group = parser.add_argument_group('字体参数（高级）')
    font_group.add_argument(
        '--font-family',
        type=str,
        default='Montserrat',
        help='字体家族名称 (默认: Montserrat)'
    )

    font_group.add_argument(
        '--font-weight',
        type=int,
        default=900,
        choices=[100, 200, 300, 400, 500, 600, 700, 800, 900],
        help='字体粗细 (100-900，默认: 900=Black)'
    )

    font_group.add_argument(
        '--font-italic',
        action='store_true',
        help='使用斜体'
    )

    font_group.add_argument(
        '--no-auto-download',
        action='store_true',
        help='禁用字体自动下载'
    )

    # 硬件加速参数
    hw_group = parser.add_argument_group('硬件加速参数')
    hw_group.add_argument(
        '--encoder',
        choices=['auto', 'videotoolbox', 'nvenc', 'qsv', 'amf', 'libx264'],
        default='auto',
        help='视频编码器 (默认: auto 自动检测最佳编码器)'
    )

    hw_group.add_argument(
        '--no-hw-accel',
        action='store_true',
        help='禁用硬件加速，强制使用 CPU (libx264)'
    )

    hw_group.add_argument(
        '--hw-info',
        action='store_true',
        help='显示硬件检测信息并退出'
    )

    hw_group.add_argument(
        '--encoding-quality',
        choices=['low', 'medium', 'high', 'ultra'],
        default='high',
        help='编码质量 (默认: high)'
    )

    # 其他选项
    parser.add_argument(
        '--no-progress',
        action='store_true',
        help='不显示进度条'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='Kinetic Typography Compositor v1.0.0'
    )

    return parser.parse_args()


def validate_files(video_path: str, srt_path: str):
    """验证输入文件是否存在"""
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        sys.exit(1)

    if not os.path.exists(srt_path):
        print(f"Error: SRT file not found: {srt_path}")
        sys.exit(1)


def create_output_directory(output_path: str):
    """创建输出目录"""
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")


def print_banner():
    """打印欢迎信息"""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║   Kinetic Typography Subtitle Compositor                 ║
║   带物理弹性动画的字幕合成工具                            ║
╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def show_hardware_info():
    """显示硬件检测信息"""
    print("\n" + "="*60)
    print("硬件加速信息")
    print("="*60 + "\n")

    if not HARDWARE_AVAILABLE:
        print("警告: 硬件检测模块不可用")
        print("请确保 src/hardware 模块已正确安装")
        return

    caps = get_hardware_info(verbose=True)

    print("\n" + "-"*60)
    print("摘要")
    print("-"*60)
    print(f"平台: {caps.platform.name}")
    print(f"架构: {caps.architecture}")

    if caps.is_apple_silicon:
        print(f"Apple Silicon: {caps.apple_chip_model}")

    if caps.gpu_name:
        print(f"GPU: {caps.gpu_name}")

    print(f"\n推荐编码器: {caps.recommended_encoder.display_name}")
    print(f"硬件加速: {'可用' if caps.has_hardware_acceleration else '不可用'}")

    print("\n" + "-"*60)
    print("可用编码器")
    print("-"*60)
    for enc in caps.available_encoders:
        hw = " (硬件)" if enc.is_hardware_accelerated else " (软件)"
        rec = " <- 推荐" if enc == caps.recommended_encoder else ""
        print(f"  - {enc.display_name}{hw}{rec}")

    print("\n" + "="*60 + "\n")


def main():
    """主函数"""
    print_banner()

    # 解析参数
    args = parse_args()

    # 处理 --hw-info 参数
    if args.hw_info:
        show_hardware_info()
        sys.exit(0)

    # 检查必需参数
    if not args.video or not args.srt:
        print("错误: 必须提供 --video 和 --srt 参数")
        print("使用 --help 查看帮助信息")
        print("使用 --hw-info 查看硬件信息（无需其他参数）")
        sys.exit(1)

    # 验证输入文件
    validate_files(args.video, args.srt)

    # 创建输出目录
    create_output_directory(args.output)

    # 解析颜色
    font_color = parse_color(args.font_color)

    # 创建字体配置
    font_config = FontConfig(
        family=args.font_family,
        weight=args.font_weight,
        italic=args.font_italic,
        size=args.font_size,
        color=font_color,
        auto_download=not args.no_auto_download
    )

    # 创建硬件加速配置
    use_hw_accel = not args.no_hw_accel
    hw_config = HardwareConfig(
        use_hardware_acceleration=use_hw_accel,
        preferred_encoder=args.encoder,
        encoding_quality=args.encoding_quality
    )

    # 打印配置
    print("\n配置信息:")
    print(f"  输入视频: {args.video}")
    print(f"  输入字幕: {args.srt}")
    print(f"  输出路径: {args.output}")
    print(f"\n物理参数:")
    print(f"  刚度 (Stiffness): {args.stiffness}")
    print(f"  阻尼 (Damping): {args.damping}")
    print(f"  质量 (Mass): {args.mass}")
    print(f"\n字体参数:")
    print(f"  字体家族: {font_config.family}")
    print(f"  字体粗细: {font_config.weight}")
    print(f"  斜体: {'是' if font_config.italic else '否'}")
    print(f"  字体大小: {font_config.size}")
    print(f"  字体颜色: {args.font_color} → {font_config.color}")
    print(f"  自动下载: {'是' if font_config.auto_download else '否'}")
    print(f"\n渲染参数:")
    print(f"  描边宽度: {args.stroke_width}")
    print(f"  Y坐标: {args.position_y}")
    print(f"\n硬件加速:")
    print(f"  启用硬件加速: {'是' if hw_config.use_hardware_acceleration else '否'}")
    print(f"  编码器: {hw_config.preferred_encoder}")
    print(f"  编码质量: {hw_config.encoding_quality}")
    print("\n" + "="*60 + "\n")

    # 执行合成
    try:
        composite_video(
            input_video_path=args.video,
            input_srt_path=args.srt,
            output_video_path=args.output,
            stiffness=args.stiffness,
            damping=args.damping,
            mass=args.mass,
            font_size=font_config.size,
            font_color=font_config.color,
            stroke_width=args.stroke_width,
            base_y_position=args.position_y,
            show_progress=not args.no_progress,
            # Font parameters
            font_family=font_config.family,
            font_weight=font_config.weight,
            font_italic=font_config.italic,
            font_auto_download=font_config.auto_download,
            # Hardware acceleration parameters
            use_hardware_accel=hw_config.use_hardware_acceleration,
            preferred_encoder=hw_config.preferred_encoder,
            encoding_quality=hw_config.encoding_quality
        )

        print("\n" + "="*60)
        print("✓ 合成完成!")
        print(f"✓ 输出文件: {os.path.abspath(args.output)}")
        print("="*60 + "\n")

    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting...")
        sys.exit(1)

    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
