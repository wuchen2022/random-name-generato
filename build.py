#!/usr/bin/env python3
"""
一键打包脚本 - 生成 Windows (.exe) / macOS (.app) 可执行文件
"""

import os
import sys
import platform
import subprocess
import shutil

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(PROJECT_DIR, "main.py")
DIST_DIR = os.path.join(PROJECT_DIR, "dist")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")

SYSTEM = platform.system()


def clean():
    """清理旧的构建文件"""
    for d in [DIST_DIR, BUILD_DIR]:
        if os.path.exists(d):
            shutil.rmtree(d)
    for f in os.listdir(PROJECT_DIR):
        if f.endswith(".spec"):
            os.remove(os.path.join(PROJECT_DIR, f))
    print("Cleaned old build files")


def install_deps():
    """安装依赖"""
    print("Installing dependencies...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "pystray", "pillow", "pyinstaller", "-q"],
        check=True, cwd=PROJECT_DIR,
    )


def build():
    """使用 PyInstaller 打包"""
    print(f"Building for {SYSTEM}...")
    print(f"Target: {MAIN_SCRIPT}")

    clean()

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "RandomNameGen",
        "--clean",
        "--noconfirm",
    ]

    # 图标
    icon_path = os.path.join(PROJECT_DIR, "icon.ico")
    if SYSTEM == "Windows" and os.path.exists(icon_path):
        cmd.extend(["--icon", icon_path])
    elif SYSTEM == "Darwin":
        icon_png = os.path.join(PROJECT_DIR, "icon.png")
        if os.path.exists(icon_png):
            cmd.extend(["--icon", icon_png])

    # 添加额外文件
    for extra in ["icon.ico", "icon.png"]:
        extra_path = os.path.join(PROJECT_DIR, extra)
        if os.path.exists(extra_path):
            cmd.extend(["--add-data", f"{extra_path}{os.pathsep}."])

    cmd.append(MAIN_SCRIPT)

    if SYSTEM == "Darwin":
        cmd.extend([
            "--osx-bundle-identifier", "com.randomnamegen.app",
        ])

    subprocess.run(cmd, check=True, cwd=PROJECT_DIR)

    # 输出文件信息
    if SYSTEM == "Windows":
        exe_path = os.path.join(DIST_DIR, "RandomNameGen.exe")
    elif SYSTEM == "Darwin":
        exe_path = os.path.join(DIST_DIR, "RandomNameGen")
    else:
        exe_path = os.path.join(DIST_DIR, "RandomNameGen")

    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\nBuild successful!")
        print(f"Output: {exe_path}")
        print(f"Size: {size_mb:.1f} MB")
    else:
        print("\nBuild failed, check errors above")


if __name__ == "__main__":
    install_deps()
    build()
