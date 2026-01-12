# 本地构建指南

本文档介绍如何从源代码构建 Remix 的独立可执行文件。

## 环境要求

### 系统要求

- **Python**: 3.8 或更高版本
- **操作系统**: macOS 10.15+, Windows 10+, 或 Linux (Ubuntu 20.04+)
- **磁盘空间**: 至少 500MB 用于构建

### 依赖工具

- pip (Python包管理器)
- PyInstaller 5.13+

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/your-repo/remix.git
cd remix
```

### 2. 安装构建依赖

```bash
pip install -r requirements-build.txt
```

这会安装：
- 运行时依赖 (numpy, opencv-python, Pillow, tqdm)
- 构建工具 (pyinstaller, pyinstaller-hooks-contrib)

### 3. 运行构建脚本

**macOS/Linux:**
```bash
./scripts/build.sh
```

**Windows (PowerShell):**
```powershell
.\scripts\build.ps1
```

### 4. 查看构建产物

构建完成后，可执行文件位于 `dist/` 目录：

```
dist/
├── remix              # macOS/Linux可执行文件
└── remix-macos-arm64  # 平台特定名称
```

## 手动构建

如果需要更多控制，可以直接使用 PyInstaller：

```bash
# 使用spec文件构建
python -m PyInstaller --clean remix.spec

# 或使用命令行参数
python -m PyInstaller \
  --onefile \
  --name remix \
  --add-data "fonts:fonts" \
  --hidden-import cv2 \
  --hidden-import numpy \
  main.py
```

## 构建配置说明

### remix.spec 文件

`remix.spec` 是 PyInstaller 的配置文件，定义了：

| 配置项 | 说明 |
|--------|------|
| `datas` | 需要嵌入的资源文件（字体等） |
| `hiddenimports` | PyInstaller无法自动检测的模块 |
| `excludes` | 排除的不需要模块（减小体积） |
| `upx` | 是否使用UPX压缩 |

### 自定义资源

如需嵌入额外资源，编辑 `remix.spec`：

```python
datas = [
    ('fonts', 'fonts'),           # 字体
    ('assets', 'assets'),         # 额外资源
    ('config.json', '.'),         # 配置文件
]
```

## 平台特定说明

### macOS

**Apple Silicon (M1/M2/M3):**
- 默认在Apple Silicon Mac上构建ARM64版本
- 如需构建Intel版本，需在Intel Mac上构建

**代码签名（可选）:**
```bash
codesign --sign - dist/remix
```

**移除隔离属性:**
```bash
xattr -d com.apple.quarantine dist/remix
```

### Windows

**PowerShell执行策略:**
如果无法运行脚本，请先设置执行策略：
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**病毒软件误报:**
某些杀毒软件可能误报PyInstaller打包的文件。这是已知问题，可添加排除项。

### Linux

**依赖库:**
确保系统安装了必要的库：
```bash
# Ubuntu/Debian
sudo apt-get install libgl1-mesa-glx libglib2.0-0

# CentOS/RHEL
sudo yum install mesa-libGL glib2
```

## 构建优化

### 减小文件体积

1. **使用UPX压缩:**
   ```bash
   # 安装UPX
   # macOS: brew install upx
   # Linux: apt install upx
   # Windows: 从 https://upx.github.io/ 下载
   ```

2. **排除不需要的模块:**
   编辑 `remix.spec` 中的 `excludes` 列表。

3. **使用--onedir而非--onefile:**
   ```bash
   python -m PyInstaller --onedir remix.spec
   ```
   这会生成目录而非单文件，启动更快但分发不便。

### 调试构建问题

1. **查看详细输出:**
   ```bash
   python -m PyInstaller --clean --log-level DEBUG remix.spec
   ```

2. **分析导入:**
   ```bash
   python -m PyInstaller --clean --debug imports remix.spec
   ```

3. **测试打包后的程序:**
   ```bash
   ./dist/remix --version
   ./dist/remix --help
   ```

## 常见问题

### Q: 构建失败，提示找不到模块

**A:** 检查 `hiddenimports` 是否包含所需模块。可以运行：
```bash
python -c "import module_name"
```
确认模块可以正常导入。

### Q: 构建后程序无法运行

**A:** 检查是否缺少动态链接库。在终端运行程序查看错误信息：
```bash
./dist/remix 2>&1
```

### Q: 字体无法加载

**A:** 确认 `datas` 中包含了 `fonts` 目录：
```python
datas = [('fonts', 'fonts')]
```

### Q: 文件体积太大

**A:** 检查是否包含了不必要的模块。可以使用 `--debug all` 查看包含的文件：
```bash
python -m PyInstaller --debug all remix.spec
```

## 相关文档

- [分发指南](README.md) - 如何使用预构建版本
- [发布流程](RELEASE.md) - 如何发布新版本
- [PyInstaller文档](https://pyinstaller.org/en/stable/)
