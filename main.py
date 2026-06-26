#!/usr/bin/env python3
"""
Random Name Generator - 随机文件/文件夹名称生成器
跨平台 (Windows / macOS)，轻量级系统托盘工具

命名规则:
  文件模式: {YYYYMMDDHHMMSS}_{random}.{ext}
    例: 20260627031245_a3f2c1.txt
  文件夹模式: {YYYYMMDDHHMMSS}_{random}
    例: 20260627031245_a3f2c1

快捷键:
  F2 (可自定义) -> 生成并自动复制到剪贴板
  Ctrl+C / Cmd+C -> 再次复制
"""

import ctypes
import tkinter as tk
from tkinter import ttk
import random
import string
import datetime
import json
import os
import sys
import platform
import subprocess
import threading

# Windows 高 DPI 适配
if platform.system() == "Windows":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PerMonitorV2
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # SystemAware
        except Exception:
            pass

# ── 配置路径 ──────────────────────────────────────────────
APP_NAME = "RandomNameGen"
SYSTEM = platform.system()
if SYSTEM == "Windows":
    CONFIG_DIR = os.path.join(os.environ.get("APPDATA", "."), APP_NAME)
else:
    CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", APP_NAME)

# ── 跨平台字体 ────────────────────────────────────────────
if SYSTEM == "Windows":
    UI_FONT = ("Microsoft YaHei UI", 9)
    UI_FONT_BOLD = ("Microsoft YaHei UI", 9, "bold")
    UI_FONT_TITLE = ("Microsoft YaHei UI", 12, "bold")
    UI_FONT_HINT = ("Microsoft YaHei UI", 8)
    UI_FONT_ABOUT = ("Microsoft YaHei UI", 16, "bold")
    UI_FONT_ABOUT_DESC = ("Microsoft YaHei UI", 9)
    MONO_FONT = ("Consolas", 9)
    MONO_FONT_BOLD = ("Consolas", 11, "bold")
else:  # macOS / Linux
    UI_FONT = ("SF Pro Text", 11) if SYSTEM == "Darwin" else ("DejaVu Sans", 9)
    UI_FONT_BOLD = ("SF Pro Text", 11, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 9, "bold")
    UI_FONT_TITLE = ("SF Pro Text", 13, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 12, "bold")
    UI_FONT_HINT = ("SF Pro Text", 9) if SYSTEM == "Darwin" else ("DejaVu Sans", 8)
    UI_FONT_ABOUT = ("SF Pro Display", 18, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans", 16, "bold")
    UI_FONT_ABOUT_DESC = ("SF Pro Text", 10) if SYSTEM == "Darwin" else ("DejaVu Sans", 9)
    MONO_FONT = ("Menlo", 10) if SYSTEM == "Darwin" else ("DejaVu Sans Mono", 9)
    MONO_FONT_BOLD = ("Menlo", 12, "bold") if SYSTEM == "Darwin" else ("DejaVu Sans Mono", 11, "bold")

CONFIG_FILE = os.path.join(CONFIG_DIR, "settings.json")

DEFAULT_CONFIG = {
    "hotkey": "F2",
    "file_ext": ".txt",
    "mode": "file",
    "stay_on_top": True,
    "start_minimized": True,
    "history": [],
    "max_history": 20,
}

# 常用文件后缀
COMMON_EXTENSIONS = [
    ".txt", ".cpp", ".h", ".py", ".js", ".ts", ".html", ".css",
    ".json", ".xml", ".md", ".go", ".rs", ".java", ".kt", ".swift",
    ".c", ".hpp", ".cs", ".rb", ".php", ".sh", ".bat", ".ps1",
    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log", ".csv",
    ".sql", ".r", ".m", ".mm", ".vue", ".jsx", ".tsx", ".scss",
    ".less", ".svg", ".png", ".jpg", ".gif", ".mp3", ".mp4",
]

# Snipaste 风格浅色配色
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

# ── 圆角控件 ──────────────────────────────────────────────
class RoundedButton(tk.Canvas):
    """圆角按钮"""
    def __init__(self, parent, text="", command=None, bg=C["btn_primary"],
                 fg=C["btn_text"], active_bg=None, active_fg=None,
                 font=UI_FONT, padx=20, pady=5,
                 radius=C["radius"], cursor="hand2", **kw):
        self._command = command
        self._text = text
        self._bg = bg
        self._fg = fg
        self._active_bg = active_bg or self._darken(bg)
        self._active_fg = active_fg or fg
        self._font = font
        self._padx = padx
        self._pady = pady
        self._radius = radius
        self._hover = False

        # 计算尺寸
        import tkinter.font as tkfont
        test_font = tkfont.Font(family=font[0], size=font[1])
        tw = test_font.measure(text)
        th = test_font.metrics("linespace")
        w = tw + padx * 2
        h = th + pady * 2

        tk.Canvas.__init__(self, parent, width=w, height=h,
                          bg=C["window_bg"], highlightthickness=0,
                          cursor=cursor, **kw)
        self._bw = w
        self._bh = h
        self._draw()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _darken(self, color):
        try:
            r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
            r = max(0, r - 25); g = max(0, g - 25); b = max(0, b - 25)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return "#cccccc"

    def delete(self, *args):
        """确保走 Canvas 原生 delete，不被 RoundedEntry 的 delete 覆盖"""
        tk.Canvas.delete(self, *args)

    def _draw(self):
        self.delete("all")
        bg = self._active_bg if self._hover else self._bg
        fg = self._active_fg if self._hover else self._fg
        self._draw_round_rect(0, 0, self._bw, self._bh, self._radius, bg)
        self.create_text(self._bw//2, self._bh//2, text=self._text,
                        fill=fg, font=self._font)

    def _draw_round_rect(self, x1, y1, x2, y2, r, color):
        d = r * 2
        self.create_arc(x1, y1, x1+d, y1+d, start=90, extent=90,
                       fill=color, outline="")
        self.create_arc(x2-d, y1, x2, y1+d, start=0, extent=90,
                       fill=color, outline="")
        self.create_arc(x1, y2-d, x1+d, y2, start=180, extent=90,
                       fill=color, outline="")
        self.create_arc(x2-d, y2-d, x2, y2, start=270, extent=90,
                       fill=color, outline="")
        self.create_rectangle(x1+r, y1, x2-r, y2, fill=color, outline="")
        self.create_rectangle(x1, y1+r, x2, y2-r, fill=color, outline="")

    def _on_enter(self, e):
        self._hover = True
        self._draw()

    def _on_leave(self, e):
        self._hover = False
        self._draw()

    def _on_click(self, e):
        if self._command:
            self._command()


class RoundedEntry(tk.Canvas):
    """圆角输入框"""
    def __init__(self, parent, textvariable=None, width=18,
                 font=MONO_FONT, radius=C["radius"], **kw):
        import tkinter.font as tkfont
        test_font = tkfont.Font(family=font[0], size=font[1])
        char_w = test_font.measure("0")
        th = test_font.metrics("linespace")
        pad = 10
        cw = int(char_w * width + pad * 2)
        ch = th + pad

        tk.Canvas.__init__(self, parent, width=cw, height=ch,
                          bg=C["window_bg"], highlightthickness=0, **kw)
        self._radius = radius
        self._cw = cw
        self._ch = ch
        self._textvariable = textvariable

        # 内部 Entry（必须在 _draw_border 之前创建，因为 delete 代理到它）
        self._entry = tk.Entry(self, textvariable=textvariable, width=width,
                               bg=C["entry_bg"], fg=C["entry_fg"],
                               relief=tk.FLAT, bd=0, font=font,
                               highlightthickness=0)
        self._entry.place(x=pad, y=pad//2, width=cw-pad*2, height=th)

        self._entry.bind("<FocusIn>", lambda e: self._draw_border(C["entry_focus"]))
        self._entry.bind("<FocusOut>", lambda e: self._draw_border(C["entry_border"]))

        self._draw_border(C["entry_border"])

    def _draw_border(self, color):
        self.delete("border")
        self._draw_round_rect(0, 0, self._cw, self._ch, self._radius, C["entry_bg"])
        self._draw_round_outline(0, 0, self._cw, self._ch, self._radius, color, 1)

    def _draw_round_rect(self, x1, y1, x2, y2, r, color):
        d = r * 2
        self.create_arc(x1, y1, x1+d, y1+d, start=90, extent=90,
                       fill=color, outline="", tags="border")
        self.create_arc(x2-d, y1, x2, y1+d, start=0, extent=90,
                       fill=color, outline="", tags="border")
        self.create_arc(x1, y2-d, x1+d, y2, start=180, extent=90,
                       fill=color, outline="", tags="border")
        self.create_arc(x2-d, y2-d, x2, y2, start=270, extent=90,
                       fill=color, outline="", tags="border")
        self.create_rectangle(x1+r, y1, x2-r, y2, fill=color, outline="", tags="border")
        self.create_rectangle(x1, y1+r, x2, y2-r, fill=color, outline="", tags="border")

    def _draw_round_outline(self, x1, y1, x2, y2, r, color, width):
        d = r * 2
        pts = []
        # 用圆角线段拼边框
        import math
        for angle in range(90, 181, 3):
            rad = math.radians(angle)
            pts.append((x1 + r - r*math.cos(rad), y1 + r - r*math.sin(rad)))
        for angle in range(180, 271, 3):
            rad = math.radians(angle)
            pts.append((x2 - r - r*math.cos(rad), y1 + r - r*math.sin(rad)))
        for angle in range(270, 361, 3):
            rad = math.radians(angle)
            pts.append((x2 - r - r*math.cos(rad), y2 - r - r*math.sin(rad)))
        for angle in range(0, 91, 3):
            rad = math.radians(angle)
            pts.append((x1 + r - r*math.cos(rad), y2 - r - r*math.sin(rad)))
        for i in range(len(pts)-1):
            self.create_line(pts[i], pts[i+1], fill=color, width=width, tags="border")
        # 直线边
        self.create_line(x1+r, y1, x2-r, y1, fill=color, width=width, tags="border")
        self.create_line(x1+r, y2, x2-r, y2, fill=color, width=width, tags="border")
        self.create_line(x1, y1+r, x1, y2-r, fill=color, width=width, tags="border")
        self.create_line(x2, y1+r, x2, y2-r, fill=color, width=width, tags="border")

    def bind(self, sequence, func, add=None):
        """代理 bind 到内部 Entry"""
        self._entry.bind(sequence, func, add)

    def delete(self, first, last=None):
        """代理到内部 Entry 或 Canvas 自身"""
        if isinstance(first, str) and last is None:
            # Canvas 标签删除，走 Canvas.delete
            tk.Canvas.delete(self, first)
        else:
            self._entry.delete(first, last)

    def get(self):
        return self._entry.get()

    def insert(self, index, string):
        self._entry.insert(index, string)

    def focus_set(self):
        self._entry.focus_set()


# ── 工具函数 ──────────────────────────────────────────────
def load_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            for k, v in DEFAULT_CONFIG.items():
                if k not in cfg:
                    cfg[k] = v
            return cfg
    except Exception:
        pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def generate_random_str(length=6):
    return ''.join(random.choices(string.hexdigits.lower(), k=length))


def generate_name(cfg):
    """生成随机名称 - 格式: {YYYYMMDDHHMMSS}_{random}"""
    now = datetime.datetime.now()
    datetime_str = now.strftime("%Y%m%d%H%M%S")
    rand_str = generate_random_str(6)

    if cfg["mode"] == "file":
        ext = cfg.get("file_ext", ".txt")
        return f"{datetime_str}_{rand_str}{ext}"
    else:
        return f"{datetime_str}_{rand_str}"


def copy_to_clipboard(text):
    """跨平台复制到剪贴板"""
    try:
        if SYSTEM == "Windows":
            proc = subprocess.Popen(
                ["clip"], stdin=subprocess.PIPE, shell=True,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            proc.communicate(input=text.encode("utf-16-le") + b"\x00\x00")
        elif SYSTEM == "Darwin":
            proc = subprocess.Popen(
                ["pbcopy"], stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            proc.communicate(input=text.encode("utf-8"))
        else:
            proc = subprocess.Popen(
                ["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            proc.communicate(input=text.encode("utf-8"))
        return True
    except Exception:
        return False


# ── 系统托盘 ──────────────────────────────────────────────
class TrayIcon:
    """系统托盘图标（在后台线程运行）"""

    def __init__(self, app):
        self.app = app
        self.icon = None
        self._running = False
        self._thread = None
        self._create_icon()

    def _create_icon_image(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return None

        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        dc = ImageDraw.Draw(image)
        dc.rounded_rectangle([2, 2, 61, 61], radius=14, fill="#89b4fa")
        dot_positions = [
            (20, 20), (44, 20),
            (32, 32),
            (20, 44), (44, 44),
        ]
        for x, y in dot_positions:
            dc.ellipse([x - 5, y - 5, x + 5, y + 5], fill="#1e1e2e")
        return image

    def _create_icon(self):
        try:
            import pystray
            image = self._create_icon_image()
            if image is None:
                self.icon = None
                return
            # 构建含快捷键的 tooltip
            hotkey = self.app.config.get("hotkey", "F2")
            tooltip = f"Random Name Generator\n{hotkey} - 生成并复制\nCtrl+C - 再次复制\n右键 - 设置"
            self.icon = pystray.Icon(
                "randomnamegen", image, tooltip,
                menu=self._create_menu()
            )
        except ImportError:
            self.icon = None

    def _create_menu(self):
        import pystray
        return pystray.Menu(
            pystray.MenuItem("生成文件名称", self._on_gen_file),
            pystray.MenuItem("生成文件夹名称", self._on_gen_folder, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("显示主窗口", self._on_show),
            pystray.MenuItem("设置...", self._on_preferences),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("重新启动", self._on_restart),
            pystray.MenuItem("退出", self._on_exit),
        )

    def _on_gen_file(self, icon=None, item=None):
        self.app.root.after(0, lambda: self.app.do_generate_file())

    def _on_gen_folder(self, icon=None, item=None):
        self.app.root.after(0, lambda: self.app.do_generate_folder())

    def _on_show(self, icon=None, item=None):
        self.app.root.after(0, self.app.show_window)

    def _on_preferences(self, icon=None, item=None):
        self.app.root.after(0, self.app.show_window)

    def _on_restart(self, icon=None, item=None):
        self.app.root.after(0, self.app.restart)

    def _on_exit(self, icon=None, item=None):
        self.app.root.after(0, self.app.exit_app)

    def run(self):
        if self.icon and not self._running:
            self._running = True
            self._thread = threading.Thread(target=self._run_tray, daemon=True)
            self._thread.start()

    def _run_tray(self):
        try:
            self.icon.run()
        except Exception:
            pass

    def stop(self):
        self._running = False
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass

    def notify(self, title, message):
        if self.icon and hasattr(self.icon, 'notify'):
            try:
                self.icon.notify(message, title)
            except Exception:
                pass



# ── 主界面 ────────────────────────────────────────────────
class RandomNameApp:
    def __init__(self):
        self.config = load_config()
        self.root = tk.Tk()
        self.root.withdraw()  # 立即隐藏，避免闪烁

        self.root.title("Random Name Generator - 设置")
        self.root.resizable(False, False)

        self._set_window_icon()
        self.root.configure(bg=C["window_bg"])

        # 窗口大小
        self.root.geometry("520x560")
        self.center_window()

        # Windows 11 圆角窗口
        self.root.after(10, self._apply_rounded_corners)

        # 置顶
        if self.config.get("stay_on_top", True):
            self.root.attributes("-topmost", True)

        self.last_generated = ""

        self.build_ui()
        self.bind_hotkey()

        self.root.bind("<Control-c>", self.on_ctrl_c)
        self.root.bind("<Command-c>", self.on_ctrl_c)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.tray = TrayIcon(self)

        if not self.config.get("start_minimized", True):
            self.root.deiconify()

        self.tray.run()

    def _apply_rounded_corners(self):
        """Windows 11 DWM 圆角窗口"""
        if SYSTEM != "Windows":
            return
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(ctypes.c_int(DWMWCP_ROUND)),
                ctypes.sizeof(ctypes.c_int),
            )
        except Exception:
            pass

    def _set_window_icon(self):
        icon_path = self._get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                if SYSTEM == "Windows":
                    self.root.iconbitmap(default=icon_path)
                else:
                    img = tk.PhotoImage(file=icon_path)
                    self.root.iconphoto(True, img)
            except Exception:
                pass

    def _get_icon_path(self):
        possible_paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png"),
        ]
        if getattr(sys, 'frozen', False):
            base = sys._MEIPASS
            possible_paths = [
                os.path.join(base, "icon.ico"),
                os.path.join(base, "icon.png"),
            ] + possible_paths
        for p in possible_paths:
            if os.path.exists(p):
                return p
        return None

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    # ── UI 构建 ────────────────────────────────────────────
    def build_ui(self):
        # 顶部标题栏
        title_bar = tk.Frame(self.root, bg=C["window_bg"], height=32)
        title_bar.pack(fill=tk.X)
        title_bar.pack_propagate(False)

        tk.Label(
            title_bar, text="Random Name Generator",
            font=UI_FONT_TITLE,
            fg=C["section_fg"], bg=C["window_bg"],
        ).pack(side=tk.LEFT, padx=16, pady=(8, 0))

        # Tab 栏
        tab_bar = tk.Frame(self.root, bg=C["tab_bar_bg"], height=36)
        tab_bar.pack(fill=tk.X, padx=0, pady=(8, 0))
        tab_bar.pack_propagate(False)

        self.tab_buttons = {}
        self.tab_frames = {}

        tabs = [
            ("general", "常规"),
            ("generator", "生成器"),
            ("about", "关于"),
        ]

        for tab_id, tab_label in tabs:
            btn = tk.Label(
                tab_bar, text=tab_label, padx=20, pady=6,
                font=UI_FONT,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT)
            btn.bind("<Button-1>", lambda e, tid=tab_id: self._switch_tab(tid))
            self.tab_buttons[tab_id] = btn

        # 分隔线
        sep = tk.Frame(self.root, bg=C["divider"], height=1)
        sep.pack(fill=tk.X)

        # Tab 内容容器
        self.tab_content = tk.Frame(self.root, bg=C["window_bg"])
        self.tab_content.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 构建各 Tab 页面
        self._build_general_tab()
        self._build_generator_tab()
        self._build_about_tab()

        # 默认显示第一个 Tab
        self._switch_tab("general")

        # 底部按钮栏
        bottom = tk.Frame(self.root, bg=C["window_bg"])
        bottom.pack(fill=tk.X, side=tk.BOTTOM, padx=16, pady=12)

        # 分隔线
        tk.Frame(bottom, bg=C["divider"], height=1).pack(fill=tk.X, pady=(0, 10))

        btn_row = tk.Frame(bottom, bg=C["window_bg"])
        btn_row.pack(fill=tk.X)

        self.always_top_var = tk.BooleanVar(value=self.config.get("stay_on_top", True))
        self._styled_check(
            btn_row, "窗口置顶", self.always_top_var, self.on_top_toggle
        ).pack(side=tk.LEFT)

        RoundedButton(
            btn_row, text="确定", command=self.on_close,
            bg=C["btn_primary"], fg=C["btn_text"],
            font=UI_FONT, padx=24, pady=5,
        ).pack(side=tk.RIGHT, padx=(6, 0))

        RoundedButton(
            btn_row, text="取消", command=self.on_close,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=24, pady=5,
        ).pack(side=tk.RIGHT)

    def _switch_tab(self, tab_id):
        """切换 Tab"""
        for tid, btn in self.tab_buttons.items():
            if tid == tab_id:
                btn.configure(
                    bg=C["tab_active"], fg=C["tab_text_act"],
                    font=UI_FONT_BOLD,
                )
            else:
                btn.configure(
                    bg=C["tab_inactive"], fg=C["tab_text"],
                    font=UI_FONT,
                )

        for tid, frame in self.tab_frames.items():
            if tid == tab_id:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()

    def _styled_check(self, parent, text, var, command):
        """Snipaste 风格复选框"""
        f = tk.Frame(parent, bg=C["window_bg"])
        cb = tk.Checkbutton(
            f, text=text, variable=var, command=command,
            bg=C["window_bg"], fg=C["label"],
            activebackground=C["window_bg"], activeforeground=C["label"],
            selectcolor=C["window_bg"],
            font=UI_FONT,
        )
        cb.pack(side=tk.LEFT)
        return f

    def _section(self, parent, title):
        """Snipaste 风格分组"""
        outer = tk.Frame(parent, bg=C["window_bg"])
        outer.pack(fill=tk.X, padx=16, pady=(12, 0))

        # 分组标题
        tk.Label(
            outer, text=title,
            fg=C["group_header"], bg=C["window_bg"],
            font=UI_FONT_BOLD,
        ).pack(anchor=tk.W)

        # 内容区域
        inner = tk.Frame(outer, bg=C["window_bg"], highlightbackground=C["divider"],
                         highlightthickness=1, padx=14, pady=10)
        inner.pack(fill=tk.X, pady=(4, 0))
        return inner

    def _row(self, parent, label_text, widget, hint=None):
        """一行：标签 + 控件 + 可选提示"""
        row = tk.Frame(parent, bg=C["window_bg"])
        row.pack(fill=tk.X, pady=3)

        tk.Label(
            row, text=label_text, fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        if isinstance(widget, tk.Widget):
            widget.pack(side=tk.LEFT, padx=(0, 8))
        else:
            widget.pack(side=tk.LEFT, padx=(0, 8))

        if hint:
            tk.Label(
                row, text=hint, fg=C["hint"], bg=C["window_bg"],
                font=UI_FONT_HINT,
            ).pack(side=tk.LEFT)

        return row

    def _styled_entry(self, parent, textvariable, width=18):
        """Snipaste 风格输入框"""
        entry = tk.Entry(
            parent, textvariable=textvariable, width=width,
            bg=C["entry_bg"], fg=C["entry_fg"],
            relief=tk.SOLID, bd=1,
            highlightthickness=0,
            font=MONO_FONT,
        )
        return entry

    def _styled_combo(self, parent, textvariable, values, width=16):
        """Snipaste 风格下拉框"""
        combo = ttk.Combobox(
            parent, textvariable=textvariable, values=values,
            width=width, state="readonly",
        )
        return combo

    def _build_general_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["general"] = frame

        # ── 快捷键 ──
        hotkey_sec = self._section(frame, "快捷键")
        hk_row = tk.Frame(hotkey_sec, bg=C["window_bg"])
        hk_row.pack(fill=tk.X)

        tk.Label(
            hk_row, text="生成快捷键:", fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        self.hotkey_var = tk.StringVar(value=self.config.get("hotkey", "F2"))
        self.hotkey_entry = RoundedEntry(hk_row, textvariable=self.hotkey_var, width=16)
        self.hotkey_entry.pack(side=tk.LEFT, padx=(0, 6))
        self.hotkey_entry.bind("<KeyPress>", self.on_hotkey_input)
        self.hotkey_entry.bind("<FocusIn>", self.on_hotkey_focus_in)

        tk.Label(
            hk_row, text="点击后按下新快捷键",
            fg=C["hint"], bg=C["window_bg"],
            font=UI_FONT_HINT,
        ).pack(side=tk.LEFT)

        # ── 历史记录 ──
        hist_sec = self._section(frame, "历史记录")
        hist_row = tk.Frame(hist_sec, bg=C["window_bg"])
        hist_row.pack(fill=tk.X)

        tk.Label(
            hist_row, text="最大记录数:", fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        self.max_hist_var = tk.StringVar(value=str(self.config.get("max_history", 20)))
        RoundedEntry(hist_row, textvariable=self.max_hist_var, width=6).pack(side=tk.LEFT)
        self.max_hist_var.trace_add("write", self._on_max_hist_change)

        RoundedButton(
            hist_row, text="清空历史", command=self._clear_history,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=12, pady=3,
        ).pack(side=tk.LEFT, padx=(12, 0))

    def _build_generator_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["generator"] = frame

        # ── 生成模式 ──
        mode_sec = self._section(frame, "默认生成模式")
        mode_row = tk.Frame(mode_sec, bg=C["window_bg"])
        mode_row.pack(fill=tk.X)

        self.mode_var = tk.StringVar(value=self.config.get("mode", "file"))
        for val, label in [("file", "文件名称"), ("folder", "文件夹名称")]:
            tk.Radiobutton(
                mode_row, text=label, variable=self.mode_var, value=val,
                command=self.on_mode_change,
                bg=C["window_bg"], fg=C["label"],
                activebackground=C["window_bg"], activeforeground=C["label"],
                selectcolor=C["window_bg"],
                font=UI_FONT,
            ).pack(side=tk.LEFT, padx=(0, 24))

        # ── 文件后缀 ──
        self.file_cfg_sec = self._section(frame, "文件后缀")
        ext_row = tk.Frame(self.file_cfg_sec, bg=C["window_bg"])
        ext_row.pack(fill=tk.X)

        tk.Label(
            ext_row, text="默认后缀:", fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        self.ext_var = tk.StringVar(value=self.config.get("file_ext", ".txt"))
        self.ext_combo = self._styled_combo(ext_row, self.ext_var, COMMON_EXTENSIONS, 14)
        self.ext_combo.pack(side=tk.LEFT)
        self.ext_combo.bind("<<ComboboxSelected>>", lambda e: self._save_gen_settings())

        # ── 命名格式预览 ──
        fmt_sec = self._section(frame, "命名格式")
        fmt_inner = tk.Frame(fmt_sec, bg=C["window_bg"])
        fmt_inner.pack(fill=tk.X)

        self.preview_var = tk.StringVar(value="点击预览...")
        preview_label = tk.Label(
            fmt_inner, textvariable=self.preview_var,
            font=MONO_FONT_BOLD,
            fg=C["preview_fg"], bg=C["preview_bg"],
            anchor=tk.CENTER, pady=10,
        )
        preview_label.pack(fill=tk.X)

        btn_row = tk.Frame(fmt_inner, bg=C["window_bg"])
        btn_row.pack(fill=tk.X, pady=(8, 0))

        RoundedButton(
            btn_row, text="生成并复制", command=self.do_generate,
            bg=C["btn_primary"], fg=C["btn_text"],
            font=UI_FONT, padx=20, pady=5,
        ).pack(side=tk.LEFT, padx=(0, 8))

        RoundedButton(
            btn_row, text="仅复制上次", command=self.do_copy,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=16, pady=5,
        ).pack(side=tk.LEFT)

        # ── 最近生成 ──
        hist_sec = self._section(frame, "最近生成（点击复制）")
        self.history_container = tk.Frame(hist_sec, bg=C["window_bg"])
        self.history_container.pack(fill=tk.X)

        self.history_labels = []
        self._refresh_history_display()

        # 初始状态
        self.on_mode_change()

    def _build_about_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["about"] = frame

        # 居中内容
        center = tk.Frame(frame, bg=C["window_bg"])
        center.pack(expand=True)

        tk.Label(
            center, text="Random Name Generator",
            font=UI_FONT_ABOUT,
            fg=C["section_fg"], bg=C["window_bg"],
        ).pack(pady=(0, 4))

        tk.Label(
            center, text="v1.0.0",
            font=UI_FONT_ABOUT_DESC,
            fg=C["hint"], bg=C["window_bg"],
        ).pack(pady=(0, 16))

        tk.Label(
            center,
            text="快速生成随机文件/文件夹名称\n"
                 "支持快捷键、系统托盘、跨平台运行\n"
                 "双击托盘图标生成文件夹名称",
            font=UI_FONT_ABOUT_DESC,
            fg=C["label"], bg=C["window_bg"],
            justify=tk.CENTER,
        ).pack(pady=(0, 16))

        tk.Label(
            center,
            text="命名格式: YYYYMMDDHHMMSS_随机码",
            font=MONO_FONT,
            fg=C["preview_fg"], bg=C["window_bg"],
        ).pack()

    # ── 热键 ────────────────────────────────────────────────
    def bind_hotkey(self):
        hotkey = self.config.get("hotkey", "F2")
        event_str = self._hotkey_to_tk_event(hotkey)
        if event_str:
            if hasattr(self, '_last_hotkey_event') and self._last_hotkey_event:
                try:
                    self.root.unbind_all(self._last_hotkey_event)
                except Exception:
                    pass
            self._last_hotkey_event = event_str
            self.root.bind_all(event_str, self.on_hotkey_press)

    def _hotkey_to_tk_event(self, key_str):
        key_str = key_str.strip()
        parts = key_str.upper().split("+")
        modifiers = []
        key = parts[-1]

        modifier_map = {
            "CTRL": "Control", "CONTROL": "Control",
            "ALT": "Alt", "SHIFT": "Shift",
            "CMD": "Command", "COMMAND": "Command",
            "META": "Meta", "WIN": "Meta",
        }
        for p in parts[:-1]:
            mapped = modifier_map.get(p.strip(), p.strip())
            modifiers.append(mapped)

        key_map = {f"F{i}": f"F{i}" for i in range(1, 13)}
        key_map.update({
            "ESC": "Escape", "ESCAPE": "Escape",
            "TAB": "Tab", "SPACE": "space",
            "RETURN": "Return", "ENTER": "Return",
            "BACKSPACE": "BackSpace",
            "DELETE": "Delete", "DEL": "Delete",
            "INSERT": "Insert", "INS": "Insert",
            "HOME": "Home", "END": "End",
            "PAGEUP": "Prior", "PAGEDOWN": "Next",
            "UP": "Up", "DOWN": "Down", "LEFT": "Left", "RIGHT": "Right",
        })
        key = key_map.get(key.strip(), key.strip().capitalize())

        if modifiers:
            return f"<{'-'.join(modifiers)}-{key}>"
        return f"<{key}>"

    def on_hotkey_press(self, event):
        if getattr(self, "_hotkey_capturing", False):
            return
        self.do_generate()

    def on_hotkey_focus_in(self, event):
        self._hotkey_capturing = True
        self.hotkey_entry.delete(0, tk.END)

    def on_hotkey_input(self, event):
        if not getattr(self, "_hotkey_capturing", False):
            return

        key = event.keysym
        if key in ("Control_L", "Control_R", "Alt_L", "Alt_R",
                    "Shift_L", "Shift_R", "Meta_L", "Meta_R", "Command"):
            return

        parts = []
        # Ctrl: 0x4 = Control, 0x8 = Mod1 (Cmd on macOS / Alt on some)
        if event.state & 0x4:
            parts.append("Ctrl")
        if event.state & 0x8:
            if SYSTEM == "Darwin":
                parts.append("Cmd")
            else:
                parts.append("Alt")
        if event.state & 0x20000:
            parts.append("Alt")
        if event.state & 0x1:
            parts.append("Shift")
        if key:
            parts.append(key)

        hotkey_str = "+".join(parts) if parts else key
        self.hotkey_var.set(hotkey_str)
        self._hotkey_capturing = False

        self.config["hotkey"] = hotkey_str
        save_config(self.config)
        self.bind_hotkey()
        return "break"

    # ── 模式切换 ────────────────────────────────────────────
    def on_mode_change(self):
        mode = self.mode_var.get()
        self.config["mode"] = mode
        save_config(self.config)

        if mode == "file":
            for child in self.file_cfg_sec.winfo_children():
                child.pack_forget()
            ext_row = tk.Frame(self.file_cfg_sec, bg=C["window_bg"])
            ext_row.pack(fill=tk.X)
            tk.Label(
                ext_row, text="默认后缀:", fg=C["label"], bg=C["window_bg"],
                font=UI_FONT, width=14, anchor=tk.W,
            ).pack(side=tk.LEFT)
            self.ext_combo.pack(side=tk.LEFT)
        else:
            self.file_cfg_sec.pack_forget()

    def _save_gen_settings(self):
        self.config["mode"] = self.mode_var.get()
        self.config["file_ext"] = self.ext_var.get()
        save_config(self.config)

    # ── 置顶 ────────────────────────────────────────────────
    def on_top_toggle(self):
        self.root.attributes("-topmost", self.always_top_var.get())
        self.config["stay_on_top"] = self.always_top_var.get()
        save_config(self.config)

    # ── 历史设置 ────────────────────────────────────────────
    def _on_max_hist_change(self, *args):
        try:
            val = int(self.max_hist_var.get())
            if val > 0:
                self.config["max_history"] = val
                save_config(self.config)
        except ValueError:
            pass

    def _clear_history(self):
        self.config["history"] = []
        save_config(self.config)
        self._refresh_history_display()

    # ── 核心功能 ────────────────────────────────────────────
    def _process_generated(self, name):
        self.last_generated = name
        self.preview_var.set(name)

        history = self.config.get("history", [])
        if name in history:
            history.remove(name)
        history.insert(0, name)
        max_h = self.config.get("max_history", 20)
        if len(history) > max_h:
            history = history[:max_h]
        self.config["history"] = history
        save_config(self.config)

        copy_to_clipboard(name)

        self._refresh_history_display()

    def do_generate(self):
        self._save_current_to_config()
        save_config(self.config)
        name = generate_name(self.config)
        self._process_generated(name)

    def do_generate_file(self):
        self._save_current_to_config()
        cfg = dict(self.config)
        cfg["mode"] = "file"
        save_config(self.config)
        name = generate_name(cfg)
        self._process_generated(name)

    def do_generate_folder(self):
        self._save_current_to_config()
        cfg = dict(self.config)
        cfg["mode"] = "folder"
        save_config(self.config)
        name = generate_name(cfg)
        self._process_generated(name)

    def _save_current_to_config(self):
        self.config["mode"] = self.mode_var.get()
        self.config["file_ext"] = self.ext_var.get()

    def do_copy(self):
        if self.last_generated:
            if copy_to_clipboard(self.last_generated):
                pass
        else:
            self.do_generate()

    def on_ctrl_c(self, event):
        self.do_copy()

    def _copy_history(self, name):
        self.last_generated = name
        self.preview_var.set(name)
        copy_to_clipboard(name)

    # ── 历史记录 UI ─────────────────────────────────────────
    def _refresh_history_display(self):
        for lbl in self.history_labels:
            lbl.destroy()
        self.history_labels.clear()

        history = self.config.get("history", [])
        if not history:
            lbl = tk.Label(
                self.history_container, text="(暂无记录)",
                fg=C["hint"], bg=C["window_bg"],
                font=UI_FONT,
            )
            lbl.pack(anchor=tk.W, pady=2)
            self.history_labels.append(lbl)
            return

        for i, name in enumerate(history[:10]):
            lbl = tk.Label(
                self.history_container, text=f"{i+1}. {name}",
                fg=C["history_fg"], bg=C["window_bg"],
                font=MONO_FONT,
                cursor="hand2", anchor=tk.W,
            )
            lbl.pack(fill=tk.X, pady=1)
            lbl.bind("<Button-1>", lambda e, n=name: self._copy_history(n))
            lbl.bind("<Enter>", lambda e, l=lbl: l.configure(fg=C["history_hover"]))
            lbl.bind("<Leave>", lambda e, l=lbl: l.configure(fg=C["history_fg"]))
            self.history_labels.append(lbl)

    # ── 窗口控制 ────────────────────────────────────────────
    def show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        except Exception as e:
            print(f"show_window error: {e}")

    def hide_window(self):
        self.root.withdraw()

    def on_close(self):
        self.save_current_config()
        self.hide_window()

    def save_current_config(self):
        self._save_current_to_config()
        self.config["stay_on_top"] = self.always_top_var.get()
        try:
            self.config["max_history"] = int(self.max_hist_var.get())
        except (ValueError, AttributeError):
            pass
        save_config(self.config)

    def restart(self):
        self.save_current_config()
        self.tray.stop()
        python = sys.executable
        os.execl(python, python, *sys.argv)

    def exit_app(self):
        self.save_current_config()
        self.tray.stop()
        self.root.destroy()
        sys.exit(0)


def main():
    app = RandomNameApp()
    app.root.mainloop()


if __name__ == "__main__":
    main()
