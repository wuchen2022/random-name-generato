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
import platform
import sys
import socket

# Windows 高 DPI 适配
if platform.system() == "Windows":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PerMonitorV2
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # SystemAware
        except Exception:
            pass

from ui import RandomNameApp


_SINGLE_INSTANCE_PORT = 51342
_MUTEX_NAME = "Global\\RandomNameGen_SingleInstance"


def _acquire_windows_mutex():
    """Windows: 使用命名 Mutex 确保单实例，返回 (success, handle)"""
    if platform.system() != "Windows":
        return True, None
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if not mutex:
        return False, None
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        kernel32.CloseHandle(mutex)
        return False, None
    return True, mutex


def _release_windows_mutex(mutex_handle):
    """释放 Windows Mutex"""
    if mutex_handle and platform.system() == "Windows":
        try:
            ctypes.windll.kernel32.CloseHandle(mutex_handle)
        except Exception:
            pass


def _is_already_running():
    """
    检查是否已有实例在运行。
    Windows 用 Mutex + Socket 双重检测，macOS/Linux 用 Socket。
    返回 (lock_sock, already_running, mutex_handle)
    """
    mutex_handle = None
    # Windows: 先检查 Mutex
    if platform.system() == "Windows":
        ok, mutex_handle = _acquire_windows_mutex()
        if not ok:
            return None, True, None
    # Socket 端口锁
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", _SINGLE_INSTANCE_PORT))
        return sock, False, mutex_handle
    except OSError:
        # Socket 失败也要释放 Mutex
        _release_windows_mutex(mutex_handle)
        return None, True, None


def _notify_existing_instance():
    """通知已有实例显示窗口"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect(("127.0.0.1", _SINGLE_INSTANCE_PORT))
        sock.sendall(b"SHOW")
        sock.close()
    except Exception:
        pass


def main():
    lock_sock, already_running, mutex_handle = _is_already_running()

    if already_running:
        print("[INFO] Another instance detected, silently exiting...")
        sys.exit(0)

    try:
        app = RandomNameApp(lock_sock=lock_sock, mutex_handle=mutex_handle)
        app.root.mainloop()
    finally:
        if lock_sock:
            try:
                lock_sock.close()
            except Exception:
                pass
        _release_windows_mutex(mutex_handle)


if __name__ == "__main__":
    main()
