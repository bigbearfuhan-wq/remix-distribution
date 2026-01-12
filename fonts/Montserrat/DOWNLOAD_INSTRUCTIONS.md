# 手动下载 Montserrat 字体

由于自动下载功能仍在完善中，请按以下步骤手动下载Montserrat字体：

## 下载步骤

1. 访问 [Google Fonts - Montserrat](https://fonts.google.com/specimen/Montserrat)

2. 点击页面右上角的 "Download family" 按钮下载字体包

3. 解压下载的 `Montserrat.zip` 文件

4. 将以下字体文件复制到此目录（`fonts/Montserrat/`）：
   - `Montserrat-BlackItalic.ttf` ⭐ **必需**（项目默认使用）
   - 其他变体（可选）：
     - `Montserrat-Black.ttf`
     - `Montserrat-Bold.ttf`
     - `Montserrat-BoldItalic.ttf`
     - 等等...

5. 验证文件已正确放置：
   ```bash
   ls -l fonts/Montserrat/Montserrat-BlackItalic.ttf
   ```

## 验证字体

运行测试脚本验证字体加载：
```bash
python3 test_font_loading.py
```

## 注意

- 确保下载的是 `.ttf` 文件（TrueType Font）
- 文件名必须完全匹配（区分大小写）
- Montserrat 字体使用 OFL 许可，可免费商用
