# 字体资源目录

此目录用于存储项目使用的字体文件。

## 自动下载

项目支持从Google Fonts自动下载字体。首次运行时，如果字体不存在，系统会自动下载。

## Montserrat 字体

本项目默认使用 **Montserrat Black 900 Italic** 字体。

### 自动下载（推荐）

运行程序时会自动下载：

```bash
python main.py --video input.mp4 --srt input.srt --output output.mp4
```

### 手动下载

如果需要手动下载：

1. 访问 [Google Fonts - Montserrat](https://fonts.google.com/specimen/Montserrat)
2. 点击 "Download family" 下载字体包
3. 解压下载的zip文件
4. 将所有 `.ttf` 文件复制到 `fonts/Montserrat/` 目录

### 字体文件结构

下载后的目录结构：

```
fonts/
└── Montserrat/
    ├── Montserrat-Thin.ttf
    ├── Montserrat-ThinItalic.ttf
    ├── Montserrat-ExtraLight.ttf
    ├── Montserrat-ExtraLightItalic.ttf
    ├── Montserrat-Light.ttf
    ├── Montserrat-LightItalic.ttf
    ├── Montserrat-Regular.ttf
    ├── Montserrat-Italic.ttf
    ├── Montserrat-Medium.ttf
    ├── Montserrat-MediumItalic.ttf
    ├── Montserrat-SemiBold.ttf
    ├── Montserrat-SemiBoldItalic.ttf
    ├── Montserrat-Bold.ttf
    ├── Montserrat-BoldItalic.ttf
    ├── Montserrat-ExtraBold.ttf
    ├── Montserrat-ExtraBoldItalic.ttf
    ├── Montserrat-Black.ttf
    └── Montserrat-BlackItalic.ttf  ← 项目默认使用
```

## 字体许可

Montserrat字体使用 [SIL Open Font License (OFL)](https://scripts.sil.org/OFL)，允许商业使用和修改。

## 支持的字体格式

- `.ttf` (TrueType Font)
- `.otf` (OpenType Font)

## 注意事项

- 字体文件不会被提交到Git仓库（已添加到 `.gitignore`）
- 字体文件总大小约 5-10 MB
- 仅在首次运行时需要下载，之后会使用本地缓存
