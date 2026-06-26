"""测试：枚举托盘工具栏的所有按钮，找到我们图标的位置"""
import ctypes
from ctypes import wintypes
import sys

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# 查找托盘工具栏
hwnd_tray = user32.FindWindowW("Shell_TrayWnd", None)
print(f"Shell_TrayWnd: 0x{hwnd_tray:X}")

hwnd_notify = user32.FindWindowExW(hwnd_tray, None, "TrayNotifyWnd", None)
print(f"TrayNotifyWnd: 0x{hwnd_notify:X}")

if hwnd_notify:
    # 尝试 SysPager
    hwnd_pager = user32.FindWindowExW(hwnd_notify, None, "SysPager", None)
    print(f"SysPager: 0x{hwnd_pager:X}")
    
    if hwnd_pager:
        hwnd_toolbar = user32.FindWindowExW(hwnd_pager, None, "ToolbarWindow32", None)
        print(f"ToolbarWindow32: 0x{hwnd_toolbar:X}")
    else:
        hwnd_toolbar = user32.FindWindowExW(hwnd_notify, None, "ToolbarWindow32", None)
        print(f"ToolbarWindow32 (direct): 0x{hwnd_toolbar:X}")
    
    # 尝试不同的子窗口类名
    print("\n枚举 TrayNotifyWnd 的子窗口:")
    
    GW_CHILD = 5
    GW_HWNDNEXT = 2
    
    child = user32.GetWindow(hwnd_notify, GW_CHILD)
    while child:
        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(child, class_name, 256)
        rect = wintypes.RECT()
        user32.GetWindowRect(child, ctypes.byref(rect))
        print(f"  子窗口: 0x{child:X} class='{class_name.value}' rect=({rect.left},{rect.top},{rect.right},{rect.bottom})")
        child = user32.GetWindow(child, GW_HWNDNEXT)

# 也枚举任务栏的直接子窗口
print("\n枚举 Shell_TrayWnd 的直接子窗口:")
child = user32.GetWindow(hwnd_tray, GW_CHILD)
while child:
    class_name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(child, class_name, 256)
    rect = wintypes.RECT()
    user32.GetWindowRect(child, ctypes.byref(rect))
    print(f"  子窗口: 0x{child:X} class='{class_name.value}' rect=({rect.left},{rect.top},{rect.right},{rect.bottom})")
    child = user32.GetWindow(child, GW_HWNDNEXT)

# 获取任务栏自身位置
taskbar_rect = wintypes.RECT()
user32.GetWindowRect(hwnd_tray, ctypes.byref(taskbar_rect))
sw = user32.GetSystemMetrics(0)
sh = user32.GetSystemMetrics(1)
print(f"\n屏幕分辨率: {sw}x{sh}")
print(f"任务栏位置: ({taskbar_rect.left},{taskbar_rect.top},{taskbar_rect.right},{taskbar_rect.bottom})")
print(f"任务栏尺寸: {taskbar_rect.right-taskbar_rect.left}x{taskbar_rect.bottom-taskbar_rect.top}")
