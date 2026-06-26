# Random Name Generator - 随机文件/文件夹名称生成器

一个轻量级跨平台系统托盘工具，快速生成随机的文件或文件夹名称。

## 功能特性

- 🎲 **文件名称生成**：格式 `{YYYYMMDDHHMMSS}_{random}.{ext}`
  - 例如：`20260627031245_a3f2c1.txt`
- 📁 **文件夹名称生成**：格式 `{YYYYMMDDHHMMSS}_{random}`
  - 例如：`20260627031245_a3f2c1`
- 📌 **系统托盘运行**：启动后最小化到系统托盘，右键菜单独立操作
- ⌨️ **全局快捷键**：默认 F2 生成并自动复制到剪贴板，可自定义
- 📋 **Ctrl+C 复制**：生成后按 Ctrl+C 即可再次复制
- 🎨 **暗色主题 UI**：美观的现代界面
- 🔧 **灵活配置**：可自定义文件后缀名
- 💾 **配置持久化**：设置自动保存

## 托盘菜单

| 菜单项 | 功能 |
|--------|------|
| 生成文件名称 | 按文件模式生成并复制到剪贴板 |
| 生成文件夹名称 | 按文件夹模式生成并复制到剪贴板 |
| 显示主窗口 | 打开设置窗口 |
| 首选项... | 打开设置窗口 |
| 重新启动 | 重启应用 |
| 退出 | 完全退出应用 |

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| F2（默认） | 生成随机名称并自动复制到剪贴板 |
| Ctrl+C / Cmd+C | 复制当前名称到剪贴板 |

## 运行方式

### 直接运行（需要 Python 3.7+）

```bash
pip install pystray pillow
python main.py
```

### 打包为独立可执行文件

#### Windows (.exe)

```bash
pip install pyinstaller pystray pillow
python build.py
# 输出: dist/RandomNameGen.exe
```

#### macOS

```bash
pip3 install pyinstaller pystray pillow
python3 build.py
# 输出: dist/RandomNameGen (可执行文件)
```

## 配置

配置文件保存在：
- Windows: `%APPDATA%/RandomNameGen/settings.json`
- macOS: `~/.config/RandomNameGen/settings.json`

## 项目结构

```
Random Name Generator/
├── main.py              # 主程序
├── build.py             # 一键打包脚本
├── icon.ico             # Windows 图标
├── icon.png             # 通用图标 (macOS)
├── requirements.txt     # 依赖
└── README.md            # 说明文档
```
