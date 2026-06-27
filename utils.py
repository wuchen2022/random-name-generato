#!/usr/bin/env python3
"""工具函数 - 名称生成、剪贴板、文件操作"""

import random
import string
import datetime
import subprocess
import os
import sys
from config import SYSTEM, APP_NAME, CONFIG_DIR, LOG_FILE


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


def open_file(path):
    """跨平台打开文件/文件夹"""
    try:
        if SYSTEM == "Windows":
            os.startfile(path)
        elif SYSTEM == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


def get_icon_path():
    """获取图标路径（支持打包后的 _MEIPASS）"""
    base = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(base, "icon.ico"),
        os.path.join(base, "icon.png"),
    ]
    if getattr(sys, 'frozen', False):
        frozen_base = sys._MEIPASS
        possible_paths = [
            os.path.join(frozen_base, "icon.ico"),
            os.path.join(frozen_base, "icon.png"),
        ] + possible_paths
    for p in possible_paths:
        if os.path.exists(p):
            return p
    return None
