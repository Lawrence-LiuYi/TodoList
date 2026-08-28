"""全局热键（Windows RegisterHotKey，经 Qt 原生事件过滤器分发，零第三方依赖）。"""
import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtCore import QAbstractNativeEventFilter, QCoreApplication

WM_HOTKEY = 0x0312
_MOD_ALT = 0x0001
_MOD_NOREPEAT = 0x4000


class GlobalHotkey(QAbstractNativeEventFilter):
    """注册形如 "Alt+T" 的全局热键，触发时调用 callback()。

    用法:
        hk = GlobalHotkey("Alt+T", on_toggle)
        hk.start()   # 注册失败（如热键被占用）返回 False
    """

    def __init__(self, accel: str, callback):
        super().__init__()
        self.callback = callback
        parts = [p.strip().upper() for p in accel.split("+") if p.strip()]
        self._mods = _MOD_ALT if "ALT" in parts else 0
        key = parts[-1] if parts else ""
        self._vk = ord(key) & 0xFF if len(key) == 1 else 0
        self._id = 0xA11C
        self._registered = False

    def start(self) -> bool:
        if sys.platform != "win32" or not self._vk:
            return False
        self._registered = bool(
            ctypes.windll.user32.RegisterHotKey(
                None, self._id, self._mods | _MOD_NOREPEAT, self._vk)
        )
        if self._registered:
            QCoreApplication.instance().installNativeEventFilter(self)
        return self._registered

    def stop(self):
        if self._registered and sys.platform == "win32":
            ctypes.windll.user32.UnregisterHotKey(None, self._id)
            self._registered = False

    def nativeEventFilter(self, eventType, message):
        if bytes(eventType) == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam == self._id:
                self.callback()
        return False, 0
