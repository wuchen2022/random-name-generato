#!/usr/bin/env python3
"""系统托盘图标"""

import tkinter as tk
import threading
from config import SYSTEM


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

    def notify(self, title, message, timeout=2):
        """显示通知，支持超时关闭"""
        if self.icon and hasattr(self.icon, 'notify'):
            try:
                self.icon.notify(message, title)
            except Exception:
                pass
        if SYSTEM == "Windows":
            self.app.root.after(0, lambda: self._show_custom_toast(title, message, timeout))

    def _show_custom_toast(self, title, message, timeout):
        """Windows 自定义通知弹窗（右下角，自动消失）"""
        try:
            toast = tk.Toplevel()
            toast.overrideredirect(True)
            toast.attributes("-topmost", True)
            toast.configure(bg="#2d2d2d")

            inner = tk.Frame(toast, bg="#2d2d2d", padx=18, pady=12,
                           highlightbackground="#555555", highlightthickness=1)
            inner.pack()

            tk.Label(inner, text=title, fg="#ffffff", bg="#2d2d2d",
                    font=("Microsoft YaHei UI", 9, "bold"),
                    anchor=tk.W).pack(fill=tk.X)
            tk.Label(inner, text=message, fg="#cccccc", bg="#2d2d2d",
                    font=("Microsoft YaHei UI", 9),
                    anchor=tk.W).pack(fill=tk.X, pady=(4, 0))

            toast.update_idletasks()
            sw = toast.winfo_screenwidth()
            sh = toast.winfo_screenheight()
            tw = toast.winfo_reqwidth()
            th = toast.winfo_reqheight()
            toast.geometry(f"+{sw - tw - 20}+{sh - th - 60}")

            toast.attributes("-alpha", 0.0)
            self._fade_in(toast)
            toast.after(int(timeout * 1000), lambda: self._fade_out(toast))
        except Exception:
            pass

    def _fade_in(self, win, step=0.05):
        alpha = win.attributes("-alpha")
        if alpha < 1.0:
            win.attributes("-alpha", min(1.0, alpha + 0.1))
            win.after(20, lambda: self._fade_in(win))

    def _fade_out(self, win, step=0.05):
        alpha = win.attributes("-alpha")
        if alpha > 0.0:
            win.attributes("-alpha", max(0.0, alpha - 0.15))
            win.after(20, lambda: self._fade_out(win))
        else:
            try:
                win.destroy()
            except Exception:
                pass
