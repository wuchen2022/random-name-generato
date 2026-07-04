#!/usr/bin/env python3
"""自定义 Tkinter 控件 - RoundedButton, RoundedEntry"""

import tkinter as tk
from config import C, UI_FONT, MONO_FONT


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
        self._draw_round_rect(0, 0, self._cw, self._ch, self._radius,
                             C["entry_bg"], outline_color=color, outline_width=1)

    def _draw_round_rect(self, x1, y1, x2, y2, r, color, outline_color=None, outline_width=0):
        import math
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
        if outline_color and outline_width > 0:
            pts = []
            steps = 24
            for i in range(steps + 1):
                angle = math.radians(90 + 90 * i / steps)
                pts.append(x1 + r - r * math.cos(angle))
                pts.append(y1 + r - r * math.sin(angle))
            for i in range(steps + 1):
                angle = math.radians(0 + 90 * i / steps)
                pts.append(x2 - r + r * math.cos(angle))
                pts.append(y1 + r - r * math.sin(angle))
            for i in range(steps + 1):
                angle = math.radians(270 + 90 * i / steps)
                pts.append(x2 - r + r * math.cos(angle))
                pts.append(y2 - r - r * math.sin(angle))
            for i in range(steps + 1):
                angle = math.radians(180 + 90 * i / steps)
                pts.append(x1 + r - r * math.cos(angle))
                pts.append(y2 - r - r * math.sin(angle))
            pts.append(pts[0])
            pts.append(pts[1])
            self.create_line(*pts, fill=outline_color, width=outline_width,
                           joinstyle=tk.ROUND, capstyle=tk.ROUND, tags="border")

    def bind(self, sequence, func, add=None):
        self._entry.bind(sequence, func, add)

    def delete(self, first, last=None):
        if isinstance(first, str) and last is None:
            tk.Canvas.delete(self, first)
        else:
            self._entry.delete(first, last)

    def get(self):
        return self._entry.get()

    def insert(self, index, string):
        self._entry.insert(index, string)

    def focus_set(self):
        self._entry.focus_set()
