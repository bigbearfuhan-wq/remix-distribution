#!/bin/bash
# @Manifest: [Auto-Update req: true] -> macOS/Linux构建脚本
# @IO: IN={Python源码, 字体资源} OUT={独立可执行文件}
# @Role: [Script] 自动化构建macOS和Linux平台的可执行文件

set -e  # 遇到错误立即退出

# =============================================================================
# Remix - Kinetic Typography Subtitle Compositor
# Build Script for macOS and Linux
# =============================================================================

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
# remix源码目录（已集成到本项目根目录）
REMIX_ROOT="$PROJECT_ROOT"

# 切换到项目根目录
cd "$PROJECT_ROOT"

# 验证 main.py 存在
if [ ! -f "$REMIX_ROOT/main.py" ]; then
    error "main.py not found. Project may be incomplete."
    exit 1
fi

info "========================================"
info "Remix Build Script"
info "========================================"
info "Project Root: $PROJECT_ROOT"

# 检测操作系统
OS="$(uname -s)"
case "$OS" in
    Darwin*)    PLATFORM="macos" ;;
    Linux*)     PLATFORM="linux" ;;
    *)          error "Unsupported OS: $OS"; exit 1 ;;
esac
info "Platform: $PLATFORM"

# 检查Python版本
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
info "Python Version: $PYTHON_VERSION"

# 检查PyInstaller是否安装
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    warning "PyInstaller not found. Installing..."
    pip3 install -r requirements-build.txt
fi

# 检查字体文件是否存在
if [ ! -d "$REMIX_ROOT/fonts/Montserrat" ] || [ -z "$(ls -A $REMIX_ROOT/fonts/Montserrat/*.ttf 2>/dev/null)" ]; then
    warning "Font files not found. Downloading fonts..."
    python3 -c "
from src.fonts.font_manager import FontManager
manager = FontManager()
manager.download_font_family('Montserrat')
"
fi

# 清理之前的构建
info "Cleaning previous build..."
rm -rf build/ dist/ __pycache__/
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true

# 运行PyInstaller
info "Building executable..."
python3 -m PyInstaller --clean remix.spec

# 检查构建结果
if [ -f "dist/remix" ]; then
    success "Build completed successfully!"

    # 获取文件大小
    SIZE=$(du -h "dist/remix" | cut -f1)
    info "Executable: dist/remix"
    info "Size: $SIZE"

    # 重命名为平台特定名称（可选）
    FINAL_NAME="remix-${PLATFORM}"
    if [ "$PLATFORM" = "macos" ]; then
        # 检测架构
        ARCH=$(uname -m)
        if [ "$ARCH" = "arm64" ]; then
            FINAL_NAME="remix-macos-arm64"
        else
            FINAL_NAME="remix-macos-x64"
        fi
    fi

    cp "dist/remix" "dist/${FINAL_NAME}"
    success "Created: dist/${FINAL_NAME}"

    # 显示使用说明
    echo ""
    info "========================================"
    info "Usage:"
    info "  ./dist/remix --video input.mp4 --srt subtitle.srt"
    info "========================================"
else
    error "Build failed! Executable not found."
    exit 1
fi
