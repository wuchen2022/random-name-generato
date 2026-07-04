#!/usr/bin/env python3
"""
一键打包脚本 - 按平台分别编译，输出到 dist/windows / dist/macos
Windows 上运行 → 生成 dist/windows/RandomNameGen.exe
macOS 上运行   → 生成 dist/macos/RandomNameGen

支持 --watch 参数启动文件监控自动编译
支持 --bump 参数自动递增版本号（patch/minor/major）
"""

import os
import sys
import json
import platform
import subprocess
import shutil
import time
import argparse
from datetime import datetime

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(PROJECT_DIR, "src")
MAIN_SCRIPT = os.path.join(SRC_DIR, "main.py")
ASSETS_DIR = os.path.join(PROJECT_DIR, "assets")
VERSION_FILE = os.path.join(ASSETS_DIR, "version.json")
CHANGELOG_FILE = os.path.join(PROJECT_DIR, "CHANGELOG.md")

SYSTEM = platform.system()

# 平台对应的输出子目录和文件名
if SYSTEM == "Windows":
    PLATFORM_DIR = "windows"
    PLATFORM_BIN = "RandomNameGen.exe"
elif SYSTEM == "Darwin":
    PLATFORM_DIR = "macos"
    PLATFORM_BIN = "RandomNameGen"
else:
    PLATFORM_DIR = SYSTEM.lower()
    PLATFORM_BIN = "RandomNameGen"

DIST_DIR = os.path.join(PROJECT_DIR, "dist", PLATFORM_DIR)
BUILD_DIR = os.path.join(PROJECT_DIR, "build", PLATFORM_DIR)

# 需要监控的目录和文件类型
WATCH_DIRS = [PROJECT_DIR]
WATCH_EXTS = {".py", ".png", ".ico", ".json"}
WATCH_EXCLUDE = {"build.py", "test_tray_buttons.py"}


def get_version():
    """读取当前版本"""
    with open(VERSION_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_version(ver):
    """保存版本号"""
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        json.dump(ver, f, indent=2)


def version_str(ver):
    """版本号转字符串"""
    return f"v{ver['major']}.{ver['minor']}.{ver['patch']}"


def bump_version(level="patch", message=""):
    """递增版本号，返回新版本字符串"""
    ver = get_version()
    if level == "major":
        ver["major"] += 1
        ver["minor"] = 0
        ver["patch"] = 0
    elif level == "minor":
        ver["minor"] += 1
        ver["patch"] = 0
    else:  # patch
        ver["patch"] += 1
    save_version(ver)
    new_ver = version_str(ver)
    print(f"Version bumped to {new_ver}")

    # 追加 CHANGELOG
    _append_changelog(new_ver, message)
    return new_ver


def _append_changelog(ver, message=""):
    """追加版本更新日志"""
    today = datetime.now().strftime("%Y-%m-%d")
    entry = f"\n## {ver} ({today})\n\n"
    if message:
        entry += f"- {message}\n"
    else:
        entry += "- 功能更新与问题修复\n"

    if os.path.exists(CHANGELOG_FILE):
        with open(CHANGELOG_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        # 插入到第一个 ## 之后（即标题之后）
        idx = content.find("\n## ")
        if idx == -1:
            content += entry
        else:
            content = content[:idx] + entry + content[idx:]
    else:
        content = f"# 更新日志\n\n记录 Random Name Generator 每个版本的修改内容。\n{entry}"

    with open(CHANGELOG_FILE, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"CHANGELOG updated: {CHANGELOG_FILE}")


def clean():
    """清理当前平台的构建文件，不影响其他平台的输出"""
    for d in [DIST_DIR, BUILD_DIR]:
        if os.path.exists(d):
            try:
                shutil.rmtree(d)
            except PermissionError:
                print(f"  [WARN] Cannot delete {d} (file in use), will overwrite")
    # 只清理当前 spec 文件
    spec_file = os.path.join(PROJECT_DIR, "RandomNameGen.spec")
    if os.path.exists(spec_file):
        try:
            os.remove(spec_file)
        except PermissionError:
            pass
    print(f"Cleaned old build files for {PLATFORM_DIR}")


def install_deps():
    """安装依赖"""
    print("Installing dependencies...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "pystray", "pillow", "pynput", "pyinstaller", "-q"],
        check=True, cwd=PROJECT_DIR,
    )


def build():
    """使用 PyInstaller 打包"""
    print(f"Building for {SYSTEM} ({PLATFORM_DIR})...")
    print(f"Target: {MAIN_SCRIPT}")

    clean()

    # 收集 src/ 下所有 .py 模块作为 hidden-import
    py_files = [f for f in os.listdir(SRC_DIR) if f.endswith(".py")]
    hidden_imports = []
    for f in py_files:
        mod_name = f[:-3]
        hidden_imports.extend(["--hidden-import", mod_name])

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "RandomNameGen",
        "--distpath", DIST_DIR,
        "--workpath", BUILD_DIR,
        "--specpath", PROJECT_DIR,
        "--paths", SRC_DIR,
        "--clean",
        "--noconfirm",
    ] + hidden_imports

    # 图标
    icon_path = os.path.join(ASSETS_DIR, "icon.ico")
    if SYSTEM == "Windows" and os.path.exists(icon_path):
        cmd.extend(["--icon", icon_path])
    elif SYSTEM == "Darwin":
        icon_png = os.path.join(ASSETS_DIR, "icon.png")
        if os.path.exists(icon_png):
            cmd.extend(["--icon", icon_png])

    # 添加额外文件（打包后保持 assets/ 子目录结构）
    for extra in ["icon.ico", "icon.png", "version.json"]:
        extra_path = os.path.join(ASSETS_DIR, extra)
        if os.path.exists(extra_path):
            cmd.extend(["--add-data", f"{extra_path}{os.pathsep}assets"])

    # CHANGELOG.md（项目根目录）
    if os.path.exists(CHANGELOG_FILE):
        cmd.extend(["--add-data", f"{CHANGELOG_FILE}{os.pathsep}."])

    cmd.append(MAIN_SCRIPT)

    if SYSTEM == "Darwin":
        cmd.extend([
            "--osx-bundle-identifier", "com.randomnamegen.app",
        ])

    subprocess.run(cmd, check=True, cwd=PROJECT_DIR)

    # 输出文件信息
    exe_path = os.path.join(DIST_DIR, PLATFORM_BIN)
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\nBuild successful!")
        print(f"Platform: {PLATFORM_DIR}")
        print(f"Output:   {exe_path}")
        print(f"Size:     {size_mb:.1f} MB")
    else:
        print("\nBuild failed, check errors above")


def watch_and_build():
    """监控文件变化，自动重新编译"""
    # 获取初始文件状态
    file_states = {}
    for watch_dir in WATCH_DIRS:
        for root, dirs, files in os.walk(watch_dir):
            # 跳过构建输出目录
            dirs[:] = [d for d in dirs if d not in ("dist", "build", ".git", "__pycache__", ".codebuddy")]
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in WATCH_EXTS and f not in WATCH_EXCLUDE:
                    path = os.path.join(root, f)
                    try:
                        file_states[path] = os.path.getmtime(path)
                    except OSError:
                        pass

    print(f"\n[WATCH] Monitoring {len(file_states)} files for changes...")
    print(f"[WATCH] Press Ctrl+C to stop\n")

    try:
        while True:
            time.sleep(1.5)
            changed = False
            current_files = set()

            for watch_dir in WATCH_DIRS:
                for root, dirs, files in os.walk(watch_dir):
                    dirs[:] = [d for d in dirs if d not in ("dist", "build", ".git", "__pycache__", ".codebuddy")]
                    for f in files:
                        ext = os.path.splitext(f)[1].lower()
                        if ext in WATCH_EXTS and f not in WATCH_EXCLUDE:
                            path = os.path.join(root, f)
                            current_files.add(path)
                            try:
                                mtime = os.path.getmtime(path)
                            except OSError:
                                continue
                            if path not in file_states:
                                # 新文件
                                file_states[path] = mtime
                                changed = True
                                print(f"[WATCH] New file: {os.path.relpath(path, PROJECT_DIR)}")
                            elif mtime != file_states[path]:
                                # 文件已修改
                                file_states[path] = mtime
                                changed = True
                                print(f"[WATCH] Changed: {os.path.relpath(path, PROJECT_DIR)}")

            # 检测已删除的文件
            removed = set(file_states.keys()) - current_files
            for path in removed:
                del file_states[path]

            if changed:
                print(f"[WATCH] Rebuilding...")
                try:
                    build()
                    print(f"[WATCH] Build complete, waiting for changes...\n")
                except Exception as e:
                    print(f"[WATCH] Build failed: {e}\n")

    except KeyboardInterrupt:
        print("\n[WATCH] Stopped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build RandomNameGen")
    parser.add_argument("--watch", "-w", action="store_true", help="Watch for file changes and auto-rebuild")
    parser.add_argument("--bump", "-b", nargs="?", const="patch", choices=["patch", "minor", "major"],
                        help="Bump version before building (patch/minor/major, default: patch)")
    parser.add_argument("--message", "-m", type=str, default="", help="CHANGELOG message for this version")
    args = parser.parse_args()

    install_deps()

    # 版本递增
    ver_str = version_str(get_version())
    if args.bump:
        ver_str = bump_version(args.bump, args.message)
    print(f"\n=== Building {ver_str} for {SYSTEM} ===")

    if args.watch:
        print("[BUILD] Initial build...")
        try:
            build()
        except Exception as e:
            print(f"[BUILD] Initial build failed: {e}")
        print()
        watch_and_build()
    else:
        build()
