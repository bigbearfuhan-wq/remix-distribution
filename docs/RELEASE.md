# 发布流程说明

本文档介绍如何发布 Remix 的新版本。

## 版本号规范

Remix 使用 [语义化版本](https://semver.org/lang/zh-CN/) (Semantic Versioning)：

```
主版本号.次版本号.修订号
MAJOR.MINOR.PATCH
```

| 类型 | 何时递增 | 示例 |
|------|----------|------|
| MAJOR | 不兼容的API变更 | 1.0.0 → 2.0.0 |
| MINOR | 向后兼容的新功能 | 1.0.0 → 1.1.0 |
| PATCH | 向后兼容的问题修复 | 1.0.0 → 1.0.1 |

### 预发布版本

- Alpha: `v1.0.0-alpha.1`
- Beta: `v1.0.0-beta.1`
- RC: `v1.0.0-rc.1`

## 自动发布流程

### 方式一：创建 GitHub Release（推荐）

1. **准备发布**
   - 确保所有代码已合并到主分支
   - 确保所有测试通过
   - 更新 CHANGELOG（如有）

2. **创建 Release**
   - 访问 GitHub 仓库 → Releases → Draft a new release
   - 输入标签名（如 `v1.0.0`）
   - 填写 Release 标题和说明
   - 点击 "Publish release"

3. **等待构建**
   - GitHub Actions 自动触发
   - 在三个平台上并行构建
   - 构建完成后自动上传到 Release

4. **验证发布**
   - 下载各平台的构建产物
   - 运行基本测试确认功能正常

### 方式二：推送标签

```bash
# 创建并推送标签
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0
```

GitHub Actions 将自动触发构建。

### 方式三：手动触发

1. 访问 GitHub 仓库 → Actions → Build and Release
2. 点击 "Run workflow"
3. 输入版本号（可选）
4. 点击 "Run workflow"

## 手动发布流程

如需手动发布（不使用CI/CD）：

### 1. 本地构建

在每个目标平台上分别构建：

**macOS:**
```bash
./scripts/build.sh
# 输出: dist/remix-macos-arm64 或 dist/remix-macos-x64
```

**Windows:**
```powershell
.\scripts\build.ps1
# 输出: dist\remix-windows-x64.exe
```

**Linux:**
```bash
./scripts/build.sh
# 输出: dist/remix-linux-x64
```

### 2. 创建压缩包

**macOS/Linux:**
```bash
cd dist
tar -czvf remix-macos-arm64.tar.gz remix-macos-arm64
tar -czvf remix-linux-x64.tar.gz remix-linux-x64
```

**Windows:**
```powershell
Compress-Archive -Path dist\remix-windows-x64.exe -DestinationPath dist\remix-windows-x64.zip
```

### 3. 上传到 GitHub Release

1. 创建 Draft Release
2. 上传所有压缩包
3. 填写 Release Notes
4. 发布

## Release Notes 模板

```markdown
## v1.0.0

### 新功能
- 功能1描述
- 功能2描述

### 改进
- 改进1描述

### 修复
- 修复1描述

### 下载

| 平台 | 下载链接 |
|------|----------|
| macOS (Apple Silicon) | [remix-macos-arm64.tar.gz](link) |
| macOS (Intel) | [remix-macos-x64.tar.gz](link) |
| Windows | [remix-windows-x64.zip](link) |
| Linux | [remix-linux-x64.tar.gz](link) |

### 使用方法

```bash
# 下载并解压
tar -xzvf remix-macos-arm64.tar.gz

# 运行
./remix --video input.mp4 --srt subtitle.srt
```
```

## 发布检查清单

### 发布前

- [ ] 所有功能已测试
- [ ] 代码已合并到主分支
- [ ] 版本号已更新（如在代码中硬编码）
- [ ] CHANGELOG 已更新
- [ ] README 已更新（如需要）

### 构建验证

- [ ] macOS (Apple Silicon) 构建成功
- [ ] macOS (Intel) 构建成功
- [ ] Windows 构建成功
- [ ] Linux 构建成功

### 功能验证

- [ ] 基本命令 `--help` 正常
- [ ] 基本命令 `--version` 正常
- [ ] 视频处理功能正常
- [ ] 字体加载正常
- [ ] 物理动画效果正常

### 发布后

- [ ] Release Notes 已填写
- [ ] 所有平台的下载链接可用
- [ ] 通知相关人员/渠道

## 回滚流程

如发现发布版本存在严重问题：

1. **删除问题版本**
   - 在 GitHub Releases 页面删除有问题的 Release
   - 删除对应的 Git 标签：
     ```bash
     git tag -d v1.0.0
     git push origin :refs/tags/v1.0.0
     ```

2. **发布修复版本**
   - 修复问题
   - 发布新的修订版本（如 v1.0.1）

## 相关文档

- [分发指南](README.md) - 用户使用说明
- [本地构建指南](BUILD.md) - 开发者构建说明
- [GitHub Actions文档](https://docs.github.com/en/actions)
