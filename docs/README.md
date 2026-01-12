# Remix 分发指南

> 无需Python环境，一键运行的字幕合成工具

## 快速开始

### 1. 下载

从 [GitHub Releases](../../releases) 下载对应平台的预构建二进制文件：

| 平台 | 文件名 | 架构 |
|------|--------|------|
| macOS (Apple Silicon) | `remix-macos-arm64.tar.gz` | M1/M2/M3 |
| macOS (Intel) | `remix-macos-x64.tar.gz` | Intel |
| Windows | `remix-windows-x64.zip` | 64-bit |
| Linux | `remix-linux-x64.tar.gz` | 64-bit |

### 2. 解压

**macOS/Linux:**
```bash
tar -xzvf remix-macos-arm64.tar.gz
chmod +x remix
```

**Windows:**
- 右键点击 `remix-windows-x64.zip`
- 选择"全部解压缩"

### 3. 运行

**基本使用：**
```bash
# macOS/Linux
./remix --video input.mp4 --srt subtitle.srt

# Windows
remix.exe --video input.mp4 --srt subtitle.srt
```

**自定义输出路径：**
```bash
./remix --video input.mp4 --srt subtitle.srt --output output/result.mp4
```

**调整物理动画参数：**
```bash
./remix --video input.mp4 --srt subtitle.srt \
  --stiffness 250 \
  --damping 15 \
  --font-size 70
```

## 命令行参数

### 必需参数

| 参数 | 说明 |
|------|------|
| `--video` | 输入视频文件路径 |
| `--srt` | SRT字幕文件路径 |

### 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--output` | `output/result.mp4` | 输出视频路径 |
| `--stiffness` | 300 | 弹簧刚度 (200-500) |
| `--damping` | 20 | 阻尼系数 (15-30) |
| `--mass` | 1.0 | 质量 (0.5-2.0) |
| `--font-size` | 160 | 字体大小 |
| `--font-color` | white | 字体颜色 |
| `--stroke-width` | 2 | 描边宽度 |
| `--position-y` | 960 | 字幕Y坐标 |

### 字体参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--font-family` | Montserrat | 字体家族 |
| `--font-weight` | 900 | 字体粗细 (100-900) |
| `--font-italic` | (flag) | 使用斜体 |

### 完整示例

```bash
./remix \
  --video 素材视频.mp4 \
  --srt 素材字幕.srt \
  --output output/final.mp4 \
  --stiffness 300 \
  --damping 20 \
  --mass 1.0 \
  --font-family Montserrat \
  --font-weight 900 \
  --font-italic \
  --font-size 160 \
  --font-color white \
  --stroke-width 2 \
  --position-y 960
```

## 物理参数调优指南

| 参数 | 效果 | 调优建议 |
|------|------|----------|
| **Stiffness (刚度)** | 值越大，弹起越快 | 200-300 较柔软，400-500 较硬 |
| **Damping (阻尼)** | 值越小，回弹越多 | 15-18 "果冻感"强，25-30 快速稳定 |
| **Mass (质量)** | 值越大，惯性越大 | 0.5-0.8 轻盈，1.5-2.0 厚重 |

## 常见问题

### macOS 安全性警告

首次运行时，macOS可能显示"无法打开，因为无法验证开发者"。

**解决方法：**
1. 打开"系统偏好设置" → "安全性与隐私"
2. 点击"仍要打开"
3. 或在终端运行：
   ```bash
   xattr -d com.apple.quarantine ./remix
   ```

### Windows SmartScreen 警告

Windows可能显示"Windows 已保护你的电脑"。

**解决方法：**
1. 点击"更多信息"
2. 点击"仍要运行"

### 字体缺失错误

预构建版本已内置 Montserrat 字体，通常不会出现此问题。

如果使用自定义字体，请确保字体文件存在于 `fonts/` 目录。

### 视频编码问题

如果输出视频无法播放，请确保系统安装了正确的视频编解码器。

推荐使用 H.264 编码的 MP4 文件作为输入。

## 支持的格式

### 输入视频
- MP4 (H.264, H.265)
- MOV
- AVI
- MKV

### 输入字幕
- SRT (SubRip)

### 输出视频
- MP4 (H.264)

## 获取帮助

```bash
./remix --help
./remix --version
```

## 相关文档

- [本地构建指南](BUILD.md) - 如何从源码构建
- [发布流程](RELEASE.md) - 如何发布新版本
