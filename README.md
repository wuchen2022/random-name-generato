# Random Name Generator - 随机文件/文件夹名称生成器

一个轻量级跨平台系统托盘工具，快速生成随机的文件或文件夹名称。

## 功能特性

- 🎲 **文件名称生成**：格式 `{YYYYMMDDHHMMSS}_{random}.{ext}`
  - 例如：`20260627031245_a3f2c1.txt`
- 📁 **文件夹名称生成**：格式 `{YYYYMMDDHHMMSS}_{random}`
  - 例如：`20260627031245_a3f2c1`
- 📌 **系统托盘运行**：启动后最小化到系统托盘，右键菜单独立操作
- 🔒 **单实例运行**：多次双击 exe 只保留一个托盘图标，自动激活已有窗口
- ⌨️ **全局快捷键**：默认 F2 全局生效，任意位置生成并自动复制到剪贴板
- 🔔 **通知提示**：生成后弹出系统通知显示名称
- 📋 **Ctrl+C / Cmd+C 复制**：生成后按快捷键即可再次复制
- 🎨 **Snipaste 风格 UI**：浅色主题，美观现代界面
- 🔧 **灵活配置**：可自定义快捷键、文件后缀名、窗口置顶、历史记录条数
- 🏷️ **四个设置 Tab**：常规、控制、生成器、关于
- 🔄 **恢复默认**：常规和控制 Tab 支持一键恢复默认设置
- 💾 **配置持久化**：设置自动保存到 `%APPDATA%/RandomNameGen/`
- 📜 **历史记录**：保留最近生成的名称列表（带滚动条），点击即可复制
- 🖱️ **悬停预览**：命名格式区域鼠标悬停自动预览新名称
- 🚀 **开机启动**：支持 Windows 开机自动启动
- 📝 **日志系统**：可选启用日志记录，方便排查问题
- 🔗 **快速访问**：UI 中一键打开配置文件夹、日志文件

## 托盘菜单

| 菜单项 | 功能 |
|--------|------|
| 生成文件名称 | 按文件模式生成并复制到剪贴板 |
| 生成文件夹名称 | 按文件夹模式生成并复制到剪贴板（默认双击） |
| 显示主窗口 | 打开设置窗口 |
| 设置... | 打开设置窗口 |
| 重新启动 | 重启应用 |
| 退出 | 完全退出应用 |

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| F2（默认，可自定义） | 全局生成随机名称并自动复制到剪贴板 |
| Ctrl+C / Cmd+C | 复制当前名称到剪贴板 |

## 设置页面

### 常规
- 开机启动开关
- 日志开关 + 打开日志文件
- 配置存储位置 + 打开文件夹
- 恢复默认设置

### 控制
- 快捷键自定义（点击输入框后按下新快捷键）
- 窗口置顶开关
- 历史记录最大条数 + 清空历史
- 恢复默认设置

### 生成器
- 默认生成模式（文件/文件夹）
- 文件后缀选择（支持 40+ 种常用格式）
- 命名格式预览（悬停自动生成预览，点击生成并复制）
- 最近生成记录（带滚动条，点击复制）

### 关于
- 应用图标、名称、版本号
- 官网、反馈、更新日志链接
- 版权信息和联系方式

## 运行方式

### 直接运行（需要 Python 3.7+）

```bash
pip install pystray pillow pynput
python main.py
```

### 打包为独立可执行文件

#### Windows (.exe)

```bash
pip install pyinstaller pystray pillow pynput
python build.py
# 输出: dist/windows/RandomNameGen.exe
```

#### 自动编译模式（文件修改时自动重新打包）

```bash
python build.py --watch
```

#### macOS

```bash
pip3 install pyinstaller pystray pillow pynput
python3 build.py
# 输出: dist/macos/RandomNameGen
```

## 配置

配置文件保存在：
- Windows: `%APPDATA%/RandomNameGen/settings.json`
- macOS: `~/.config/RandomNameGen/settings.json`

可配置项：快捷键、生成模式（文件/文件夹）、文件后缀、窗口置顶、历史记录最大条数、开机启动、日志开关等。

## 项目结构

```
Random Name Generator/
├── main.py              # 入口文件（DPI 适配 + 单实例检测 + 启动）
├── ui.py                # 主界面逻辑（所有 Tab 页面）
├── config.py            # 配置常量、字体、配色、读写
├── utils.py             # 工具函数（名称生成、剪贴板、文件操作）
├── logging_utils.py     # 日志系统
├── widgets.py           # 自定义 Tkinter 控件（RoundedButton、RoundedEntry）
├── tray.py              # 系统托盘图标
├── build.py             # 一键打包脚本（支持 --watch 自动编译）
├── icon.ico             # Windows 图标
├── icon.png             # 通用图标 (macOS)
├── requirements.txt     # 依赖
└── README.md            # 说明文档
```
