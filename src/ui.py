#!/usr/bin/env python3
"""主界面 - RandomNameApp"""

import ctypes
import tkinter as tk
from tkinter import ttk
import os
import sys
import subprocess
import re
import socket
import threading

from config import (
    SYSTEM, APP_NAME, CONFIG_DIR, CONFIG_FILE, LOG_FILE,
    UI_FONT, UI_FONT_BOLD, UI_FONT_TITLE, UI_FONT_HINT,
    UI_FONT_ABOUT, UI_FONT_ABOUT_DESC, UI_FONT_ABOUT_SMALL,
    MONO_FONT, MONO_FONT_BOLD,
    C, VERSION, COPYRIGHT, CONTACT, ABOUT_LINKS,
    COMMON_EXTENSIONS, DEFAULT_CONFIG,
    load_config, save_config, read_changelog,
)
from logging_utils import init_logging, log_info, log_error
from utils import generate_name, copy_to_clipboard, open_file, get_icon_path
from widgets import RoundedButton, RoundedEntry
from tray import TrayIcon


class RandomNameApp:
    def __init__(self, lock_sock=None, mutex_handle=None):
        self.config = load_config()
        self._lock_sock = lock_sock
        self._mutex_handle = mutex_handle

        if self.config.get("logging_enabled", False):
            init_logging()

        self.root = tk.Tk()
        self.root.withdraw()

        self.root.title("Random Name Generator - 设置")
        self.root.resizable(False, False)

        self._set_window_icon()
        self.root.configure(bg=C["window_bg"])

        self.root.geometry("640x780")
        self.center_window()

        self.root.after(10, self._apply_rounded_corners)

        self.always_top_var = tk.BooleanVar(value=self.config.get("stay_on_top", True))
        if self.config.get("stay_on_top", True):
            self.root.attributes("-topmost", True)

        self.last_generated = ""

        self.build_ui()
        self.bind_hotkey()

        self.root.bind("<Control-c>", self.on_ctrl_c)
        self.root.bind("<Command-c>", self.on_ctrl_c)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.tray = TrayIcon(self)

        # 启动单实例监听（必须在 tray.run() 之前，确保后续实例连接时监听器已就绪）
        if self._lock_sock:
            self._start_instance_listener()

        if not self.config.get("start_minimized", True):
            self.root.deiconify()

        self.tray.run()

    # ── 窗口工具 ────────────────────────────────────────────
    def _apply_rounded_corners(self):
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
        icon_path = get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                if SYSTEM == "Windows":
                    self.root.iconbitmap(default=icon_path)
                else:
                    img = tk.PhotoImage(file=icon_path)
                    self.root.iconphoto(True, img)
            except Exception:
                pass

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
            ("control", "控制"),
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

        sep = tk.Frame(self.root, bg=C["divider"], height=1)
        sep.pack(fill=tk.X)

        self.tab_content = tk.Frame(self.root, bg=C["window_bg"])
        self.tab_content.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self._build_general_tab()
        self._build_control_tab()
        self._build_generator_tab()
        self._build_about_tab()

        self._switch_tab("general")

        # 底部按钮栏
        bottom = tk.Frame(self.root, bg=C["window_bg"])
        bottom.pack(fill=tk.X, side=tk.BOTTOM, padx=16, pady=12)

        tk.Frame(bottom, bg=C["divider"], height=1).pack(fill=tk.X, pady=(0, 10))

        btn_row = tk.Frame(bottom, bg=C["window_bg"])
        btn_row.pack(fill=tk.X)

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

    # ── UI 辅助 ────────────────────────────────────────────
    def _add_tooltip(self, widget, text):
        """给控件添加鼠标悬停 tooltip"""
        tip_win = None

        def _show(event):
            nonlocal tip_win
            if tip_win:
                return
            x = event.x_root + 12
            y = event.y_root + 12
            tip_win = tk.Toplevel(widget)
            tip_win.wm_overrideredirect(True)
            tip_win.wm_geometry(f"+{x}+{y}")
            tip_win.attributes("-topmost", True)
            label = tk.Label(
                tip_win, text=text,
                bg="#ffffcc", fg="#333333",
                font=UI_FONT, relief=tk.SOLID, bd=1,
                padx=6, pady=2,
            )
            label.pack()

        def _hide(event):
            nonlocal tip_win
            if tip_win:
                tip_win.destroy()
                tip_win = None

        widget.bind("<Enter>", _show, add="+")
        widget.bind("<Leave>", _hide, add="+")

    def _styled_check(self, parent, text, var, command):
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
        outer = tk.Frame(parent, bg=C["window_bg"])
        outer.pack(fill=tk.X, padx=16, pady=(12, 0))

        tk.Label(
            outer, text=title,
            fg=C["group_header"], bg=C["window_bg"],
            font=UI_FONT_BOLD,
        ).pack(anchor=tk.W)

        inner = tk.Frame(outer, bg=C["window_bg"], highlightbackground=C["divider"],
                         highlightthickness=1, padx=14, pady=10)
        inner.pack(fill=tk.X, pady=(4, 0))
        return outer, inner

    def _row(self, parent, label_text, widget, hint=None):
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
        entry = tk.Entry(
            parent, textvariable=textvariable, width=width,
            bg=C["entry_bg"], fg=C["entry_fg"],
            relief=tk.SOLID, bd=1,
            highlightthickness=0,
            font=MONO_FONT,
        )
        return entry

    def _styled_combo(self, parent, textvariable, values, width=16):
        combo = ttk.Combobox(
            parent, textvariable=textvariable, values=values,
            width=width, state="readonly",
        )
        return combo

    # ── 常规 Tab ────────────────────────────────────────────
    def _build_general_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["general"] = frame

        # 开机启动
        _, auto_sec = self._section(frame, "开机启动")
        auto_row = tk.Frame(auto_sec, bg=C["window_bg"])
        auto_row.pack(fill=tk.X)

        self.auto_start_var = tk.BooleanVar(value=self.config.get("auto_start", False))
        self._styled_check(
            auto_row, "开机时自动启动 Random Name Generator", self.auto_start_var, self._on_auto_start_change
        ).pack(side=tk.LEFT)

        # 日志
        _, log_sec = self._section(frame, "日志")
        log_row = tk.Frame(log_sec, bg=C["window_bg"])
        log_row.pack(fill=tk.X)

        self.logging_var = tk.BooleanVar(value=self.config.get("logging_enabled", False))
        self._styled_check(
            log_row, "启用日志记录", self.logging_var, self._on_logging_change
        ).pack(side=tk.LEFT)

        RoundedButton(
            log_row, text="打开日志文件", command=self._open_log_file,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=12, pady=3,
        ).pack(side=tk.LEFT, padx=(12, 0))

        # 配置存储位置
        _, cfg_sec = self._section(frame, "配置存储位置")

        # 路径行（可能很长，使用省略号截断 + tooltip）
        path_row = tk.Frame(cfg_sec, bg=C["window_bg"])
        path_row.pack(fill=tk.X)

        # 截断路径以适应窗口
        display_path = CONFIG_DIR
        max_path_chars = 55
        if len(display_path) > max_path_chars:
            display_path = "..." + display_path[-(max_path_chars - 3):]

        cfg_path_label = tk.Label(
            path_row, text=display_path,
            fg=C["history_fg"], bg=C["window_bg"],
            font=UI_FONT, anchor=tk.W, cursor="hand2",
        )
        cfg_path_label.pack(side=tk.LEFT)
        cfg_path_label.bind("<Button-1>", lambda e: self._open_config_dir())
        # 完整路径 tooltip
        self._add_tooltip(cfg_path_label, CONFIG_DIR)

        RoundedButton(
            path_row, text="打开文件夹", command=self._open_config_dir,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=10, pady=3,
        ).pack(side=tk.RIGHT)

        # 恢复默认按钮
        btn_row = tk.Frame(frame, bg=C["window_bg"])
        btn_row.pack(fill=tk.X, padx=16, pady=(16, 8))
        RoundedButton(
            btn_row, text="恢复默认设置", command=self._reset_general_defaults,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=16, pady=5,
        ).pack(side=tk.RIGHT)

    def _reset_general_defaults(self):
        """重置常规 Tab 为默认值"""
        self.auto_start_var.set(DEFAULT_CONFIG["auto_start"])
        self.logging_var.set(DEFAULT_CONFIG["logging_enabled"])
        self.config["auto_start"] = DEFAULT_CONFIG["auto_start"]
        self.config["logging_enabled"] = DEFAULT_CONFIG["logging_enabled"]
        save_config(self.config)
        if SYSTEM == "Windows":
            self._set_windows_startup(DEFAULT_CONFIG["auto_start"])
        if DEFAULT_CONFIG["logging_enabled"]:
            init_logging()

    # ── 控制 Tab ────────────────────────────────────────────
    def _build_control_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["control"] = frame

        # 快捷键
        _, hotkey_sec = self._section(frame, "快捷键")
        hk_row = tk.Frame(hotkey_sec, bg=C["window_bg"])
        hk_row.pack(fill=tk.X)

        tk.Label(
            hk_row, text="生成快捷键:", fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        self.hotkey_var = tk.StringVar(value=self.config.get("hotkey", "F3"))
        self.hotkey_entry = RoundedEntry(hk_row, textvariable=self.hotkey_var, width=16)
        self.hotkey_entry.pack(side=tk.LEFT, padx=(0, 6))
        self.hotkey_entry.bind("<KeyPress>", self.on_hotkey_input)
        self.hotkey_entry.bind("<FocusIn>", self.on_hotkey_focus_in)

        tk.Label(
            hk_row, text="点击后按下新快捷键",
            fg=C["hint"], bg=C["window_bg"],
            font=UI_FONT_HINT,
        ).pack(side=tk.LEFT)

        # 窗口行为
        _, win_sec = self._section(frame, "窗口行为")
        win_row = tk.Frame(win_sec, bg=C["window_bg"])
        win_row.pack(fill=tk.X)

        self._styled_check(
            win_row, "窗口置顶", self.always_top_var, self.on_top_toggle
        ).pack(side=tk.LEFT)

        # 历史记录
        _, hist_sec = self._section(frame, "历史记录")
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

        # 恢复默认按钮
        btn_row = tk.Frame(frame, bg=C["window_bg"])
        btn_row.pack(fill=tk.X, padx=16, pady=(16, 8))
        RoundedButton(
            btn_row, text="恢复默认设置", command=self._reset_control_defaults,
            bg=C["btn_default"], fg=C["btn_default_t"],
            active_bg="#d0d0d0",
            font=UI_FONT, padx=16, pady=5,
        ).pack(side=tk.RIGHT)

    def _reset_control_defaults(self):
        """重置控制 Tab 为默认值"""
        self.hotkey_var.set(DEFAULT_CONFIG["hotkey"])
        self.always_top_var.set(DEFAULT_CONFIG["stay_on_top"])
        self.max_hist_var.set(str(DEFAULT_CONFIG["max_history"]))
        self.config["hotkey"] = DEFAULT_CONFIG["hotkey"]
        self.config["stay_on_top"] = DEFAULT_CONFIG["stay_on_top"]
        self.config["max_history"] = DEFAULT_CONFIG["max_history"]
        self.root.attributes("-topmost", DEFAULT_CONFIG["stay_on_top"])
        save_config(self.config)
        self.bind_hotkey()

    # ── 生成器 Tab ──────────────────────────────────────────
    def _build_generator_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["generator"] = frame

        # 生成模式
        _, mode_sec = self._section(frame, "默认生成模式")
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

        # 文件后缀
        self.file_cfg_sec_outer, self.file_cfg_sec = self._section(frame, "文件后缀")
        ext_row = tk.Frame(self.file_cfg_sec, bg=C["window_bg"])
        ext_row.pack(fill=tk.X)

        tk.Label(
            ext_row, text="默认后缀:", fg=C["label"], bg=C["window_bg"],
            font=UI_FONT, width=14, anchor=tk.W,
        ).pack(side=tk.LEFT)

        self.ext_var = tk.StringVar(value=self.config.get("file_ext", ".txt"))
        self.ext_combo = self._styled_combo(ext_row, self.ext_var, COMMON_EXTENSIONS, 14)
        self.ext_combo.pack(side=tk.LEFT)
        self.ext_combo.bind("<<ComboboxSelected>>", lambda e: [self._save_gen_settings(), self._update_preview()])

        # 命名格式预览
        self.fmt_sec_outer, self.fmt_sec = self._section(frame, "命名格式（鼠标悬停预览新名称）")
        fmt_inner = tk.Frame(self.fmt_sec, bg=C["window_bg"])
        fmt_inner.pack(fill=tk.X)

        self.preview_var = tk.StringVar(value="点击预览...")
        self.preview_label = tk.Label(
            fmt_inner, textvariable=self.preview_var,
            font=MONO_FONT_BOLD,
            fg=C["preview_fg"], bg=C["preview_bg"],
            anchor=tk.CENTER, pady=10,
            cursor="hand2",
        )
        self.preview_label.pack(fill=tk.X)

        self._preview_hover_timer = None
        self.preview_label.bind("<Enter>", self._on_preview_hover_enter)
        self.preview_label.bind("<Leave>", self._on_preview_hover_leave)
        self.preview_label.bind("<Button-1>", lambda e: self.do_generate())

        tk.Label(
            fmt_inner, text="鼠标悬停自动预览 ｜ 点击生成并复制",
            fg=C["hint"], bg=C["window_bg"],
            font=UI_FONT_HINT, anchor=tk.CENTER,
        ).pack(fill=tk.X, pady=(4, 0))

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

        # 最近生成（带滚动条）
        _, hist_sec = self._section(frame, "最近生成（点击复制）")

        # Canvas + Scrollbar 实现滚动历史记录
        hist_container = tk.Frame(hist_sec, bg=C["window_bg"])
        hist_container.pack(fill=tk.BOTH, expand=True)

        hist_canvas = tk.Canvas(hist_container, bg=C["window_bg"], highlightthickness=0, height=120)
        hist_scrollbar = tk.Scrollbar(hist_container, orient=tk.VERTICAL, command=hist_canvas.yview)
        self.history_container = tk.Frame(hist_canvas, bg=C["window_bg"])

        self.history_container.bind(
            "<Configure>",
            lambda e: hist_canvas.configure(scrollregion=hist_canvas.bbox("all"))
        )

        def _on_hist_canvas_configure(event):
            hist_canvas.itemconfig("hist_win", width=event.width)
        hist_canvas.bind("<Configure>", _on_hist_canvas_configure)

        hist_canvas.create_window((0, 0), window=self.history_container, anchor=tk.NW, tags="hist_win")
        hist_canvas.configure(yscrollcommand=hist_scrollbar.set)

        hist_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        hist_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 鼠标滚轮支持
        def _on_mousewheel(event):
            hist_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        hist_canvas.bind("<Enter>", lambda e: hist_canvas.bind_all("<MouseWheel>", _on_mousewheel))
        hist_canvas.bind("<Leave>", lambda e: hist_canvas.unbind_all("<MouseWheel>"))

        self.history_labels = []
        self._refresh_history_display()

        # 初始状态
        self.on_mode_change()
        self._update_preview()

    # ── 关于 Tab (Snipaste 风格) ─────────────────────────────
    def _build_about_tab(self):
        frame = tk.Frame(self.tab_content, bg=C["window_bg"])
        self.tab_frames["about"] = frame

        # 让内容垂直居中
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        center = tk.Frame(frame, bg=C["window_bg"])
        center.grid(row=0, column=0)

        # ── 顶部: 图标 + 应用名称 ──
        top_area = tk.Frame(center, bg=C["window_bg"])
        top_area.pack(pady=(0, 6))

        # 尝试加载图标
        icon_path = get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                from PIL import Image, ImageTk
                img = Image.open(icon_path)
                img = img.resize((48, 48), Image.LANCZOS)
                self.about_icon = ImageTk.PhotoImage(img)
                tk.Label(
                    top_area, image=self.about_icon,
                    bg=C["window_bg"],
                ).pack(pady=(0, 8))
            except Exception:
                pass

        tk.Label(
            top_area, text="Random Name Generator",
            font=UI_FONT_ABOUT,
            fg=C["section_fg"], bg=C["window_bg"],
        ).pack()

        tk.Label(
            top_area, text=VERSION,
            font=UI_FONT_ABOUT_DESC,
            fg=C["hint"], bg=C["window_bg"],
        ).pack(pady=(2, 0))

        # ── 分隔线 ──
        sep1 = tk.Frame(center, bg=C["divider"], height=1)
        sep1.pack(fill=tk.X, pady=(16, 16))

        # ── 支持 区域 ──
        support_label = tk.Label(
            center, text="支持",
            font=UI_FONT_BOLD,
            fg=C["group_header"], bg=C["window_bg"],
        )
        support_label.pack(anchor=tk.W, padx=0)

        support_frame = tk.Frame(center, bg=C["window_bg"])
        support_frame.pack(fill=tk.X, pady=(6, 0))

        for i, (link_label, link_url, link_short) in enumerate(ABOUT_LINKS):
            row = tk.Frame(support_frame, bg=C["window_bg"])
            row.pack(fill=tk.X, pady=3)

            tk.Label(
                row, text=link_label,
                font=UI_FONT_ABOUT_DESC,
                fg=C["label"], bg=C["window_bg"],
                width=10, anchor=tk.W,
            ).pack(side=tk.LEFT)

            url_lbl = tk.Label(
                row, text=link_short,
                font=UI_FONT_ABOUT_DESC,
                fg=C["history_fg"], bg=C["window_bg"],
                cursor="hand2", anchor=tk.W,
            )
            url_lbl.pack(side=tk.LEFT, padx=(12, 0))
            url_lbl.bind("<Button-1>", lambda e, u=link_url: self._open_about_link(u))
            url_lbl.bind("<Enter>", lambda e, l=url_lbl: l.configure(fg=C["btn_primary"]))
            url_lbl.bind("<Leave>", lambda e, l=url_lbl: l.configure(fg=C["history_fg"]))
            # 完整链接 tooltip
            self._add_tooltip(url_lbl, link_url)

        # ── 分隔线 ──
        sep2 = tk.Frame(center, bg=C["divider"], height=1)
        sep2.pack(fill=tk.X, pady=(16, 12))

        # ── 底部: 版权 + 联系方式 ──
        tk.Label(
            center, text=COPYRIGHT,
            font=UI_FONT_ABOUT_SMALL,
            fg=C["hint"], bg=C["window_bg"],
        ).pack()

        contact_label = tk.Label(
            center, text=f"联系: {CONTACT}",
            font=UI_FONT_ABOUT_SMALL,
            fg=C["history_fg"], bg=C["window_bg"],
            cursor="hand2",
        )
        contact_label.pack(pady=(2, 0))
        contact_label.bind("<Button-1>", lambda e: self._copy_contact())

    def _open_about_link(self, url):
        """打开关于页面链接"""
        import webbrowser
        if url.startswith("mailto:"):
            try:
                copy_to_clipboard(CONTACT)
                self.tray.notify("已复制", f"邮箱: {CONTACT}", timeout=2)
            except Exception:
                pass
        elif url.endswith("CHANGELOG.md"):
            self._show_changelog_dialog()
        else:
            webbrowser.open(url)

    def _show_changelog_dialog(self):
        """弹出更新日志窗口"""
        dialog = tk.Toplevel(self.root)
        dialog.title("更新日志")
        dialog.geometry("560x420")
        dialog.resizable(True, True)
        dialog.configure(bg=C["window_bg"])
        dialog.transient(self.root)
        dialog.grab_set()

        # 图标
        icon_path = get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                dialog.iconbitmap(default=icon_path)
            except Exception:
                pass

        # 居中
        dialog.update_idletasks()
        dw = dialog.winfo_width()
        dh = dialog.winfo_height()
        sw = dialog.winfo_screenwidth()
        sh = dialog.winfo_screenheight()
        x = (sw - dw) // 2
        y = (sh - dh) // 2
        dialog.geometry(f"+{x}+{y}")

        # 文本区域 + 滚动条
        text_frame = tk.Frame(dialog, bg=C["window_bg"])
        text_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        text_widget = tk.Text(
            text_frame, wrap=tk.WORD,
            bg=C["window_bg"], fg=C["section_fg"],
            font=UI_FONT,
            relief=tk.FLAT,
            padx=8, pady=8,
        )
        scrollbar = tk.Scrollbar(text_frame, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 加载并插入内容
        content = read_changelog()
        text_widget.insert("1.0", content)
        text_widget.configure(state=tk.DISABLED)

        # 底部关闭按钮
        btn_row = tk.Frame(dialog, bg=C["window_bg"])
        btn_row.pack(fill=tk.X, padx=12, pady=(0, 12))
        RoundedButton(
            btn_row, text="关闭", command=dialog.destroy,
            bg=C["btn_primary"], fg=C["btn_text"],
            font=UI_FONT, padx=20, pady=5,
        ).pack(side=tk.RIGHT)

    def _copy_contact(self):
        """复制联系方式到剪贴板"""
        copy_to_clipboard(CONTACT)
        self.tray.notify("已复制", f"联系方式: {CONTACT}", timeout=2)

    # ── 全局热键 ────────────────────────────────────────────
    def bind_hotkey(self):
        hotkey = self.config.get("hotkey", "F3")
        event_str = self._hotkey_to_tk_event(hotkey)
        if event_str:
            if hasattr(self, '_last_hotkey_event') and self._last_hotkey_event:
                try:
                    self.root.unbind_all(self._last_hotkey_event)
                except Exception:
                    pass
            self._last_hotkey_event = event_str
            self.root.bind_all(event_str, self.on_hotkey_press)
        self._start_global_hotkey(hotkey)

    def _start_global_hotkey(self, hotkey_str):
        if hasattr(self, '_hotkey_listener') and self._hotkey_listener is not None:
            try:
                self._hotkey_listener.stop()
            except Exception:
                pass
        self._hotkey_listener = None

        hotkey_str = hotkey_str.strip()
        print(f"[INFO] Registering global hotkey: {hotkey_str}")

        # 优先尝试 keyboard 库（无需管理员权限，更稳定）
        try:
            import keyboard
            # 先清除之前的热键
            try:
                keyboard.remove_hotkey(self._keyboard_hotkey_id)
            except Exception:
                pass
            self._keyboard_hotkey_id = keyboard.add_hotkey(
                hotkey_str.lower().replace(" ", ""),
                lambda: self.root.after(0, self.do_generate),
                suppress=False,
            )
            print(f"[INFO] Global hotkey registered via keyboard: {hotkey_str}")
            return
        except ImportError:
            print("[INFO] 'keyboard' library not installed, trying pynput...")
        except Exception as e:
            print(f"[WARN] keyboard hotkey failed: {e}, trying pynput...")

        # 备用方案：pynput
        try:
            from pynput import keyboard as pynput_kb
        except ImportError:
            print("[WARN] pynput not installed, hotkey only works when window focused")
            return
        except Exception as e:
            print(f"[WARN] pynput init failed: {e}")
            return

        try:
            parts = hotkey_str.upper().split("+")
            key_name = parts[-1].strip()
            modifiers_needed = set()
            modifier_map = {
                "CTRL": pynput_kb.Key.ctrl, "CONTROL": pynput_kb.Key.ctrl,
                "ALT": pynput_kb.Key.alt, "SHIFT": pynput_kb.Key.shift,
                "CMD": pynput_kb.Key.cmd, "COMMAND": pynput_kb.Key.cmd,
                "META": pynput_kb.Key.cmd, "WIN": pynput_kb.Key.cmd,
            }
            for p in parts[:-1]:
                mapped = modifier_map.get(p.strip())
                if mapped:
                    modifiers_needed.add(mapped)

            # 使用正则精确匹配 F1-F12（避免 F12 误匹配为 F1）
            if re.match(r'^F([1-9]|1[0-2])$', key_name):
                target_key = getattr(pynput_kb.Key, f"f{key_name[1:]}", None)
            else:
                special_keys = {
                    "ESC": pynput_kb.Key.esc, "ESCAPE": pynput_kb.Key.esc,
                    "TAB": pynput_kb.Key.tab, "SPACE": pynput_kb.Key.space,
                    "ENTER": pynput_kb.Key.enter, "RETURN": pynput_kb.Key.enter,
                    "BACKSPACE": pynput_kb.Key.backspace,
                    "DELETE": pynput_kb.Key.delete, "DEL": pynput_kb.Key.delete,
                    "INSERT": pynput_kb.Key.insert, "INS": pynput_kb.Key.insert,
                    "HOME": pynput_kb.Key.home, "END": pynput_kb.Key.end,
                    "PAGEUP": pynput_kb.Key.page_up, "PAGEDOWN": pynput_kb.Key.page_down,
                    "UP": pynput_kb.Key.up, "DOWN": pynput_kb.Key.down,
                    "LEFT": pynput_kb.Key.left, "RIGHT": pynput_kb.Key.right,
                    "CAPSLOCK": pynput_kb.Key.caps_lock,
                }
                target_key = special_keys.get(key_name)
                if target_key is None:
                    # 普通字母/数字键
                    from pynput.keyboard import KeyCode
                    target_key = KeyCode.from_char(key_name.lower())
                    if target_key is None:
                        target_key = key_name.lower()

            self._pressed_modifiers = set()

            def on_press(key):
                if key in modifiers_needed:
                    self._pressed_modifiers.add(key)
                if key == target_key:
                    if self._pressed_modifiers == modifiers_needed:
                        if not getattr(self, "_hotkey_capturing", False):
                            self.root.after(0, self.do_generate)

            def on_release(key):
                if key in self._pressed_modifiers:
                    self._pressed_modifiers.discard(key)

            listener = pynput_kb.Listener(on_press=on_press, on_release=on_release)
            listener.daemon = True
            listener.start()
            self._hotkey_listener = listener
            print(f"[INFO] Global hotkey registered via pynput: {hotkey_str}")
        except Exception as e:
            print(f"[ERROR] Failed to register global hotkey: {e}")

    def _hotkey_to_tk_event(self, key_str):
        """将快捷键字符串转换为 Tkinter 事件绑定格式"""
        key_str = key_str.strip()
        parts = key_str.upper().split("+")
        modifiers = []
        key = parts[-1].strip()

        modifier_map = {
            "CTRL": "Control", "CONTROL": "Control",
            "ALT": "Alt", "SHIFT": "Shift",
            "CMD": "Command", "COMMAND": "Command",
            "META": "Meta", "WIN": "Meta",
        }
        for p in parts[:-1]:
            mapped = modifier_map.get(p.strip(), p.strip().capitalize())
            modifiers.append(mapped)

        # F1-F12 精确匹配（避免 F12 被误匹配为 F1）
        if re.match(r'^F([1-9]|1[0-2])$', key):
            tk_key = key
        else:
            key_map = {
                "ESC": "Escape", "ESCAPE": "Escape",
                "TAB": "Tab", "SPACE": "space",
                "RETURN": "Return", "ENTER": "Return",
                "BACKSPACE": "BackSpace",
                "DELETE": "Delete", "DEL": "Delete",
                "INSERT": "Insert", "INS": "Insert",
                "HOME": "Home", "END": "End",
                "PAGEUP": "Prior", "PAGEDOWN": "Next",
                "UP": "Up", "DOWN": "Down", "LEFT": "Left", "RIGHT": "Right",
            }
            tk_key = key_map.get(key, key.capitalize())

        if modifiers:
            return f"<{'-'.join(modifiers)}-{tk_key}>"
        return f"<{tk_key}>"

    def on_hotkey_press(self, event):
        if getattr(self, "_hotkey_capturing", False):
            return
        self.do_generate()

    def on_hotkey_focus_in(self, event):
        self._hotkey_capturing = True

    def on_hotkey_input(self, event):
        """捕获快捷键输入（用 keyboard 库检测实际按下的修饰键）"""
        if not getattr(self, "_hotkey_capturing", False):
            return

        key = event.keysym
        # 忽略单独的修饰键按下
        if key in ("Control_L", "Control_R", "Alt_L", "Alt_R",
                    "Shift_L", "Shift_R", "Meta_L", "Meta_R", "Command"):
            return

        parts = []

        # 用 keyboard 库检测实际按下的修饰键（非阻塞，精确可靠）
        # 避免使用 event.state，因为 Windows 上功能键(F1-F12)的 state
        # 会错误地包含 0x20000 位，导致误判为 Alt 被按下
        try:
            import keyboard
            if keyboard.is_pressed('ctrl'):
                parts.append("Ctrl")
            if keyboard.is_pressed('shift'):
                parts.append("Shift")
            if keyboard.is_pressed('alt'):
                parts.append("Alt")
            # macOS Command 键
            if SYSTEM == "Darwin" and (keyboard.is_pressed('cmd') or keyboard.is_pressed('command') or keyboard.is_pressed('windows')):
                parts.append("Cmd")
        except (ImportError, Exception):
            # keyboard 不可用时，回退到 event.state
            # 但只检测 Ctrl 和 Shift（这两个在 Windows 上可靠）
            state = event.state
            if state & 0x4:
                parts.append("Ctrl")
            if state & 0x1:
                parts.append("Shift")

        # 格式化键名：功能键保持大写，字母转大写
        if re.match(r'^F([1-9]|1[0-2])$', key, re.IGNORECASE):
            display_key = key.upper()
        elif len(key) == 1:
            display_key = key.upper()
        else:
            display_key = key.capitalize()

        parts.append(display_key)
        hotkey_str = "+".join(parts)

        self._hotkey_capturing = False
        self.hotkey_var.set(hotkey_str)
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
            if not self.file_cfg_sec_outer.winfo_ismapped():
                self.file_cfg_sec_outer.pack(
                    fill=tk.X, padx=16, pady=(12, 0),
                    before=self.fmt_sec_outer,
                )
            if not self.ext_combo.winfo_exists():
                for child in self.file_cfg_sec.winfo_children():
                    child.destroy()
                ext_row = tk.Frame(self.file_cfg_sec, bg=C["window_bg"])
                ext_row.pack(fill=tk.X)
                tk.Label(
                    ext_row, text="默认后缀:", fg=C["label"], bg=C["window_bg"],
                    font=UI_FONT, width=14, anchor=tk.W,
                ).pack(side=tk.LEFT)
                self.ext_combo = self._styled_combo(ext_row, self.ext_var, COMMON_EXTENSIONS, 14)
                self.ext_combo.pack(side=tk.LEFT)
                self.ext_combo.bind("<<ComboboxSelected>>", lambda e: self._save_gen_settings())
        else:
            self.file_cfg_sec_outer.pack_forget()

        self._update_preview()

    def _update_preview(self):
        mode = self.mode_var.get()
        if mode == "file":
            ext = self.ext_var.get()
            self.preview_var.set(f"YYYYMMDDHHMMSS_随机码{ext}")
        else:
            self.preview_var.set("YYYYMMDDHHMMSS_随机码")

    def _save_gen_settings(self):
        self.config["mode"] = self.mode_var.get()
        self.config["file_ext"] = self.ext_var.get()
        save_config(self.config)

    # ── 预览悬停生成 ────────────────────────────────────────
    def _on_preview_hover_enter(self, event):
        if self._preview_hover_timer:
            self.root.after_cancel(self._preview_hover_timer)
        self._preview_hover_timer = self.root.after(300, self._hover_preview_generate)

    def _on_preview_hover_leave(self, event):
        if self._preview_hover_timer:
            self.root.after_cancel(self._preview_hover_timer)
            self._preview_hover_timer = None

    def _hover_preview_generate(self):
        self._save_current_to_config()
        name = generate_name(self.config)
        self._process_generated(name)
        self._preview_hover_timer = None

    # ── 常规设置 ────────────────────────────────────────────
    def _on_auto_start_change(self):
        self.config["auto_start"] = self.auto_start_var.get()
        save_config(self.config)
        if SYSTEM == "Windows":
            self._set_windows_startup(self.auto_start_var.get())

    def _set_windows_startup(self, enable):
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_SET_VALUE,
            )
            if enable:
                exe_path = sys.executable
                if not getattr(sys, 'frozen', False):
                    exe_path = f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                else:
                    exe_path = f'"{sys.executable}" --minimized'
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, exe_path)
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception:
            pass

    def _on_logging_change(self):
        self.config["logging_enabled"] = self.logging_var.get()
        save_config(self.config)
        if self.logging_var.get():
            init_logging()

    def _open_log_file(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(LOG_FILE):
            open_file(LOG_FILE)
        else:
            open(LOG_FILE, "w", encoding="utf-8").close()
            open_file(LOG_FILE)

    def _open_config_dir(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        open_file(CONFIG_DIR)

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

        mode_label = "文件" if self.config.get("mode", "file") == "file" else "文件夹"
        log_info(f"生成{mode_label}名称: {name}")

        self.tray.notify(
            "已生成并复制",
            f"{mode_label}名称: {name}",
            timeout=2
        )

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

    # ── 历史记录 UI（带滚动条）─────────────────────────────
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

        for i, name in enumerate(history):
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
            if self.always_top_var.get():
                self.root.attributes("-topmost", True)
            self.root.lift()
            self.root.focus_force()
            # 短暂置顶确保窗口能弹出到最前
            self.root.attributes("-topmost", True)
            if not self.always_top_var.get():
                self.root.after(500, lambda: self.root.attributes("-topmost", False))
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
        self.config["auto_start"] = self.auto_start_var.get()
        self.config["logging_enabled"] = self.logging_var.get()
        try:
            self.config["max_history"] = int(self.max_hist_var.get())
        except (ValueError, AttributeError):
            pass
        save_config(self.config)

    def _start_instance_listener(self):
        """监听其他实例发来的激活窗口请求"""
        def _listen():
            self._lock_sock.settimeout(5)
            self._lock_sock.listen(1)
            while True:
                try:
                    conn, _ = self._lock_sock.accept()
                    data = conn.recv(1024)
                    if data == b"SHOW":
                        self.root.after(0, self.show_window)
                    conn.close()
                except socket.timeout:
                    continue
                except OSError:
                    break

        t = threading.Thread(target=_listen, daemon=True)
        t.start()

    def restart(self):
        self.save_current_config()
        self.tray.stop()
        # 释放单实例锁，避免新进程启动时冲突
        if self._lock_sock:
            try:
                self._lock_sock.close()
            except Exception:
                pass
        # 释放 Windows Mutex
        import ctypes
        if self._mutex_handle:
            try:
                ctypes.windll.kernel32.CloseHandle(self._mutex_handle)
            except Exception:
                pass
        # 用 Popen 启动新进程，旧进程随后退出，确保资源完全释放
        if getattr(sys, 'frozen', False):
            # 打包后：直接启动 exe 自身
            subprocess.Popen([sys.executable], close_fds=True)
        else:
            # 源码运行
            subprocess.Popen([sys.executable] + sys.argv, close_fds=True)
        self.root.destroy()
        sys.exit(0)

    def exit_app(self):
        self.save_current_config()
        if hasattr(self, '_hotkey_listener') and self._hotkey_listener:
            try:
                self._hotkey_listener.stop()
            except Exception:
                pass
        if hasattr(self, '_keyboard_hotkey_id'):
            try:
                import keyboard
                keyboard.remove_hotkey(self._keyboard_hotkey_id)
            except Exception:
                pass
        self.tray.stop()
        self.root.destroy()
        sys.exit(0)
