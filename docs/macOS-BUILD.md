# macOS 打包指南

## 环境要求

1. **macOS 系统**（建议 macOS 10.15 或更高版本）
2. **Python 3.7+**（推荐使用 Homebrew 安装）
3. **依赖包**：`pystray`, `pillow`, `pynput`, `keyboard`, `pyinstaller`

## 打包步骤

### 1. 安装 Python（如果未安装）
```bash
# 使用 Homebrew 安装 Python
brew install python@3.14
```

### 2. 克隆项目并进入目录
```bash
git clone <项目地址>
cd "Random Name Generator"
```

### 3. 安装依赖
```bash
pip3 install -r requirements.txt
```

### 4. 执行打包
```bash
python3 build.py
```
打包完成后，可执行文件位于 `dist/macos/RandomNameGen`

### 5. 自动编译模式（可选）
```bash
python3 build.py --watch
```
此模式会监控文件变化并自动重新编译。

## 运行说明

### 首次运行权限设置
在 macOS 上首次运行时，需要授予以下权限：

1. **辅助功能权限**（Accessibility）
   - 系统提示时点击"允许"
   - 或手动设置：系统偏好设置 → 安全性与隐私 → 隐私 → 辅助功能
   - 添加 `RandomNameGen` 到允许列表

2. **屏幕录制权限**（Screen Recording）
   - 系统提示时点击"允许"  
   - 或手动设置：系统偏好设置 → 安全性与隐私 → 隐私 → 屏幕录制
   - 添加 `RandomNameGen` 到允许列表

### 启动方式
```bash
# 直接运行
./dist/macos/RandomNameGen

# 后台运行
nohup ./dist/macos/RandomNameGen &
```

## 应用签名（可选）
如果要分发应用，建议使用开发者证书签名：

```bash
# 1. 安装 Xcode 命令行工具
xcode-select --install

# 2. 创建签名证书（需要有开发者账号）
# 在 Xcode 中创建开发者证书

# 3. 签名应用
codesign --force --deep --sign "Developer ID Application: Your Name (TeamID)" dist/macos/RandomNameGen
```

## 打包为 .app 格式（可选）
如果需要 .app 格式，修改 `build.py`：

```python
# 在 build() 函数中添加
if SYSTEM == "Darwin":
    cmd.extend([
        "--osx-bundle-identifier", "com.randomnamegen.app",
        "--osx-bundle-identifier", "com.randomnamegen.app",
        "--osx-bundle-identifier", "com.randomnamegen.app",
    ])
```

然后运行：
```bash
python3 build.py
```

## 已知问题与解决方案

### 1. 系统托盘图标不显示
- 确保 `pystray` 正确安装
- macOS 菜单栏图标可能需要重启应用一次才能正常显示

### 2. 全局快捷键无效
- 确保已授予辅助功能和屏幕录制权限
- 重启应用使权限生效
- 尝试使用 `Cmd+Shift+F3` 等组合键（避免与其他应用冲突）

### 3. 应用闪退
- 检查控制台日志：`./dist/macos/RandomNameGen 2>&1 | cat`
- 确保所有依赖都已正确打包
- 尝试重新安装依赖：`pip3 uninstall pystray pillow pynput keyboard pyinstaller && pip3 install -r requirements.txt`

### 4. Gatekeeper 警告
- 如果出现"无法打开，因为开发者无法验证"，右键点击应用 → 打开
- 或进入系统偏好设置 → 安全性与隐私 → 通用 → 点击"仍要打开"
- 使用开发者证书签名可避免此问题

## 测试
打包完成后，建议进行以下测试：

1. **基本功能测试**：
   ```bash
   ./dist/macos/RandomNameGen
   ```
   检查是否能正常启动，系统托盘图标是否显示

2. **快捷键测试**：
   - 按默认 `F3` 键测试名称生成
   - 按 `Cmd+C` 测试复制功能
   - 在设置中修改快捷键并测试

3. **系统托盘测试**：
   - 右键点击菜单栏图标，测试所有菜单项
   - 测试"生成文件名称"和"生成文件夹名称"

4. **通知测试**：
   - 生成名称后应显示右下角黑色弹窗通知

## 文件结构
打包后的应用结构：
```
dist/macos/
├── RandomNameGen          # 可执行文件
└── RandomNameGen.app/     # 如果打包为 .app 格式
    ├── Contents/
    │   ├── Info.plist
    │   ├── MacOS/RandomNameGen
    │   └── Resources/...
```

## 注意事项
1. 首次启动较慢，因为系统需要验证应用
2. 菜单栏图标可能需要几秒才会出现
3. 建议使用 `--windowed` 模式打包（已包含）以避免终端窗口
4. 如需静默启动，可添加 `--minimized` 参数：`./dist/macos/RandomNameGen --minimized`