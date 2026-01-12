# Scripts Module Manifest

> ⚠️ AUTO-SYNC REQUIRED

## Architecture

构建和发布自动化脚本集合。
提供跨平台的构建脚本，将Python项目打包为独立的可执行文件。

## Module Index

| File | Role | Public Exports |
|------|------|----------------|
| `build.sh` | [Script] macOS/Linux构建脚本 | N/A |
| `build.ps1` | [Script] Windows构建脚本 | N/A |

## Dependencies

- IN: {Python源码, 字体资源, PyInstaller, remix.spec}
- OUT: {平台二进制文件 (dist/remix*)}

## Key Features

- 自动检测目标平台（macOS/Linux/Windows）
- 自动安装构建依赖
- 自动下载缺失的字体资源
- 清理旧的构建产物
- 生成平台特定的可执行文件名

## Usage

### macOS/Linux

```bash
# 确保脚本可执行
chmod +x scripts/build.sh

# 运行构建
./scripts/build.sh
```

### Windows (PowerShell)

```powershell
# 运行构建
.\scripts\build.ps1
```

## Output

构建成功后，可执行文件位于 `dist/` 目录：

| 平台 | 文件名 |
|------|--------|
| macOS (ARM64) | `remix-macos-arm64` |
| macOS (x64) | `remix-macos-x64` |
| Windows | `remix-windows-x64.exe` |
| Linux | `remix-linux-x64` |

## Related Files

- `../remix.spec` - PyInstaller配置文件
- `../requirements-build.txt` - 构建依赖声明
- `../.github/workflows/release.yml` - CI/CD自动构建工作流
