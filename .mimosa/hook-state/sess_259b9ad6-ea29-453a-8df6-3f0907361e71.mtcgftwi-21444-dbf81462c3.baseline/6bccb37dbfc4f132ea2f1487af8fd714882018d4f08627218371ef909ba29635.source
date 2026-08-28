"""Windows DWM 毛玻璃（Blur Behind，SetWindowCompositionAttribute）。

该 API 未被微软正式文档化，但自 Win10 起长期稳定可用；任何一步失败都
静默返回 False，界面自动退化为纯半透明背景，不影响功能。
"""
import ctypes
import sys

_ACCENT_ENABLE_BLURBEHIND = 3
_WCA_ACCENT_POLICY = 19


class _AccentPolicy(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),   # 0xAABBGGRR
        ("AnimationId", ctypes.c_int),
    ]


class _WinCompAttrData(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t),
    ]


def _set_accent(hwnd: int, state: int, color: int = 0) -> bool:
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        accent = _AccentPolicy(state, 2, color, 0)
        data = _WinCompAttrData(
            _WCA_ACCENT_POLICY,
            ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
            ctypes.sizeof(accent),
        )
        ok = ctypes.windll.user32.SetWindowCompositionAttribute(int(hwnd), ctypes.byref(data))
        return bool(ok)
    except Exception:
        return False


def enable_blur(hwnd: int, rgb=(255, 255, 255), alpha: int = 0x46) -> bool:
    """开启毛玻璃。rgb 为底色染色，alpha 为染色不透明度（0~255）。"""
    r, g, b = rgb
    color = (alpha << 24) | (b << 16) | (g << 8) | r
    return _set_accent(hwnd, _ACCENT_ENABLE_BLURBEHIND, color)


def disable_blur(hwnd: int) -> bool:
    """关闭毛玻璃，恢复纯半透明。"""
    return _set_accent(hwnd, 0)
