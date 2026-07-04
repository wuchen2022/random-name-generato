#!/usr/bin/env python3
"""配置常量、路径、字体、配色、配置读写"""

import os
import json
import platform

SYSTEM = platform.system()
APP_NAME = "RandomNameGen"

# ── 配置路径 ──────────────────────────────────────────────
if SYSTEM == "Windows":
    CONFIG_DIR = os.path.join(os.environ.get("APPDATA", "."), APP_NAME)
else:
    CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", APP_NAME)

CONFIG_FILE = os.path.join(CONFIG_DIR, "settings.json")
LOG_FILE = os.path.join(CONFIG_DIR, "app.log")

# ── 跨平台字体 ────────────────────────────────────────────
if SYSTEM == "Windows":
    UI_FONT = ("Microsoft YaHei UI", 9)
    UI_FONT_BOLD = ("Microsoft YaHei UI", 9, "bold")
    UI_FONT_TITLE = ("Microsoft YaHei UI", 12, "bold")
    UI_FONT_HINT = ("Microsoft YaHei UI", 8)
    UI_FONT_ABOUT = ("Microsoft YaHei UI", 16, "bold")
    UI_FONT_ABOUT_DESC = ("Microsoft YaHei UI", 9)
    UI_FONT_ABOUT_SMALL = ("Microsoft YaHei UI", 8)
    MONO_FONT = ("Consolas", 9)
    MONO_FONT_BOLD = ("Consolas", 11, "bold")
else:  # macOS / Linux
    UI_FONT = ("SF Pro Text", 11) if SYSTEM == "Darwin" else ("DejaVu Sans", 9)
    UI_FONT_BOLD = ("SF Pro Text", 11, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 9, "bold")
    UI_FONT_TITLE = ("SF Pro Text", 13, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 12, "bold")
    UI_FONT_HINT = ("SF Pro Text", 9) if SYSTEM == "Darwin" else ("DejaVu Sans", 8)
    UI_FONT_ABOUT = ("SF Pro Display", 18, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 16, "bold")
    UI_FONT_ABOUT_DESC = ("SF Pro Text", 10) if SYSTEM == "Darwin" else ("DejaVu Sans", 9)
    UI_FONT_ABOUT_SMALL = ("SF Pro Text", 9) if SYSTEM == "Darwin" else ("DejaVu Sans", 8)
    MONO_FONT = ("Menlo", 10) if SYSTEM == "Darwin" else ("DejaVu Sans Mono", 9)
    MONO_FONT_BOLD = ("Menlo", 12, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans Mono", 11, "bold")

# ── 默认配置 ──────────────────────────────────────────────
DEFAULT_CONFIG = {
    "hotkey": "F3",
    "file_ext": ".txt",
    "mode": "file",
    "stay_on_top": True,
    "start_minimized": True,
    "auto_start": False,
    "logging_enabled": False,
    "history": [],
    "max_history": 20,
}

# ── 常用文件后缀 ──────────────────────────────────────────
COMMON_EXTENSIONS = [
    ".txt", ".cpp", ".h", ".py", ".js", ".ts", ".html", ".css",
    ".json", ".xml", ".md", ".go", ".rs", ".java", ".kt", ".swift",
    ".c", ".hpp", ".cs", ".rb", ".php", ".sh", ".bat", ".ps1",
    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log", ".csv",
    ".sql", ".r", ".m", ".mm", ".vue", ".jsx", ".tsx", ".scss",
    ".less", ".svg", ".png", ".jpg", ".gif", ".mp3", ".mp4",
]

# ── Snipaste 风格浅色配色 ─────────────────────────────────
C = {
    "window_bg":    "#ffffff",
    "tab_bar_bg":   "#e8e8e8",
    "tab_active":   "#ffffff",
    "tab_inactive": "#e8e8e8",
    "tab_text":     "#333333",
    "tab_text_act": "#0078d4",
    "section_bg":   "#ffffff",
    "section_fg":   "#1a1a1a",
    "label":        "#333333",
    "hint":         "#999999",
    "entry_bg":     "#ffffff",
    "entry_fg":     "#333333",
    "entry_border": "#cccccc",
    "entry_focus":  "#0078d4",
    "btn_primary":  "#0078d4",
    "btn_text":     "#ffffff",
    "btn_default":  "#e1e1e1",
    "btn_default_t": "#333333",
    "divider":      "#e0e0e0",
    "check_bg":     "#ffffff",
    "preview_bg":   "#f5f5f5",
    "preview_fg":   "#0078d4",
    "status_fg":    "#999999",
    "history_fg":   "#666666",
    "history_hover":"#0078d4",
    "group_header": "#0078d4",
    "radius": 6,
}

# ── 项目根路径 ────────────────────────────────────────────
import sys as _sys

def _get_project_root():
    """获取项目根目录（兼容 PyInstaller 打包和 src/ 子目录结构）"""
    if getattr(_sys, 'frozen', False):
        return _sys._MEIPASS
    else:
        # config.py 位于 src/ 子目录，项目根为其父目录
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── 版本信息 ──────────────────────────────────────────────

def _get_version():
    """从 version.json 读取版本号（兼容 PyInstaller 打包）"""
    try:
        vpath = os.path.join(_get_project_root(), "assets", "version.json")
        if os.path.exists(vpath):
            with open(vpath, "r", encoding="utf-8") as f:
                v = json.load(f)
            return f"v{v['major']}.{v['minor']}.{v['patch']}"
    except Exception:
        pass
    return "v1.0.0"

VERSION = _get_version()
COPYRIGHT = "Copyright 2026"
CONTACT = "1036542915@qq.com"
CHANGELOG_PATH = os.path.join(_get_project_root(), "CHANGELOG.md")


def read_changelog():
    """读取更新日志内容（兼容 PyInstaller 打包）"""
    try:
        if os.path.exists(CHANGELOG_PATH):
            with open(CHANGELOG_PATH, "r", encoding="utf-8") as f:
                content = f.read()
            if content.strip():
                return content
            print(f"[WARN] CHANGELOG.md exists but is empty: {CHANGELOG_PATH}")
        else:
            print(f"[WARN] CHANGELOG.md not found: {CHANGELOG_PATH}")
    except Exception as e:
        print(f"[ERROR] read_changelog failed: {e}, path: {CHANGELOG_PATH}")
    return "# 更新日志\n\n暂无内容。"


ABOUT_LINKS = [
    ("官网", "https://github.com/yourname/random-name-generator", "GitHub"),
    ("反馈", "mailto:1036542915@qq.com", "1036542915@qq.com"),
    ("更新日志", CHANGELOG_PATH, "本地查看"),
]


# 需要强制更新的配置项（旧默认值 -> 新默认值）
_MIGRATED_DEFAULTS = {
    "hotkey": "F3",  # 从 F2 迁移到 F3
}


def load_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            changed = False
            for k, v in DEFAULT_CONFIG.items():
                if k not in cfg:
                    cfg[k] = v
                    changed = True
            # 强制更新已迁移的默认值
            for k, new_default in _MIGRATED_DEFAULTS.items():
                if k in cfg and cfg[k] == "F2":
                    cfg[k] = new_default
                    changed = True
            if changed:
                save_config(cfg)
            return cfg
    except Exception:
        pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
