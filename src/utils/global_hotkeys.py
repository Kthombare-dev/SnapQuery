"""Windows global hotkey manager using RegisterHotKey and native event filter."""
from __future__ import annotations

import sys
import ctypes
from ctypes import wintypes
from typing import Callable, Dict, Tuple

from PyQt6.QtCore import QObject, QAbstractNativeEventFilter, QAbstractEventDispatcher


class _WinHotkeyFilter(QAbstractNativeEventFilter):
    """Native event filter to capture WM_HOTKEY and dispatch callbacks."""

    def __init__(self, id_to_callback: Dict[int, Callable[[], None]]):
        super().__init__()
        self.id_to_callback = id_to_callback

    def nativeEventFilter(self, event_type: bytes, message: int) -> Tuple[bool, int]:
        # Only handle Windows messages
        if event_type != b"windows_generic_MSG":
            return False, 0
        try:
            # Safely read MSG struct from pointer address
            msg = MSG.from_address(int(message))
            if msg.message == WM_HOTKEY:
                hotkey_id = int(msg.wParam)
                callback = self.id_to_callback.get(hotkey_id)
                if callback:
                    callback()
                    return True, 0
        except Exception:
            pass
        return False, 0


class GlobalHotkeyManager(QObject):
    """Registers and manages global hotkeys on Windows.

    Limitations: Windows only. No-op on other platforms.
    """

    def __init__(self):
        super().__init__()
        self._next_id = 1
        self._id_to_callback: Dict[int, Callable[[], None]] = {}
        self._registered: Dict[Tuple[int, int], int] = {}
        self._filter: _WinHotkeyFilter | None = None
        self._user32 = None

        if sys.platform == "win32":
            self._setup_windows_api()

    def _setup_windows_api(self):
        self._user32 = ctypes.windll.user32
        # Install native event filter once
        self._filter = _WinHotkeyFilter(self._id_to_callback)
        dispatcher = QAbstractEventDispatcher.instance()
        if dispatcher is not None:
            dispatcher.installNativeEventFilter(self._filter)
        else:
            # Defer installation until the event loop is ready
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, self._install_filter_later)

    def _install_filter_later(self):
        try:
            dispatcher = QAbstractEventDispatcher.instance()
            if dispatcher is not None and self._filter is not None:
                dispatcher.installNativeEventFilter(self._filter)
        except Exception:
            pass

    def register(self, shortcut: str, callback: Callable[[], None]) -> bool:
        """Register a global hotkey like 'Ctrl+S', 'Ctrl+Shift+S', 'Ctrl+Enter', 'Esc', 'F1'."""
        if sys.platform != "win32":
            return False
        try:
            modifiers, vk = parse_shortcut(shortcut)
            key = (modifiers, vk)
            if key in self._registered:
                return True
            hotkey_id = self._next_id
            self._next_id += 1
            ok = self._user32.RegisterHotKey(None, hotkey_id, modifiers, vk)
            if ok:
                self._id_to_callback[hotkey_id] = callback
                self._registered[key] = hotkey_id
                return True
            else:
                # Could not register (in use or unsupported); log to stdout for now
                try:
                    print(f"GlobalHotkeyManager: failed to register '{shortcut}' (mods={modifiers}, vk={vk})")
                except Exception:
                    pass
                return False
        except Exception:
            return False

    def unregister_all(self):
        if sys.platform != "win32":
            return
        try:
            for (modifiers, vk), hotkey_id in list(self._registered.items()):
                try:
                    self._user32.UnregisterHotKey(None, hotkey_id)
                except Exception:
                    pass
                self._id_to_callback.pop(hotkey_id, None)
                self._registered.pop((modifiers, vk), None)
        finally:
            if self._filter is not None:
                try:
                    QAbstractEventDispatcher.instance().removeNativeEventFilter(self._filter)
                except Exception:
                    pass
                self._filter = None


# Windows constants and structures
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

WM_HOTKEY = 0x0312


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", wintypes.POINT),
    ]


VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
VK_S = ord("S")
VK_P = ord("P")
VK_R = ord("R")
VK_N = ord("N")
VK_H = ord("H")
VK_Q = ord("Q")
VK_C = ord("C")
VK_F1 = 0x70


def parse_shortcut(shortcut: str) -> Tuple[int, int]:
    """Parse a limited set of shortcuts into (modifiers, vk)."""
    parts = [p.strip() for p in shortcut.split("+")]
    modifiers = 0
    key = None
    for p in parts:
        up = p.upper()
        if up in ("CTRL", "CONTROL"):
            modifiers |= MOD_CONTROL
        elif up == "SHIFT":
            modifiers |= MOD_SHIFT
        elif up in ("ALT",):
            modifiers |= MOD_ALT
        elif up in ("WIN", "META"): 
            modifiers |= MOD_WIN
        else:
            key = up

    if key is None:
        raise ValueError("No key in shortcut")

    # Map special keys
    special_map = {
        "ENTER": VK_RETURN,
        "RETURN": VK_RETURN,
        "ESC": VK_ESCAPE,
        "ESCAPE": VK_ESCAPE,
        "F1": VK_F1,
        "S": VK_S,
        "P": VK_P,
        "R": VK_R,
        "N": VK_N,
        "H": VK_H,
        "Q": VK_Q,
        "C": VK_C,
    }
    if key in special_map:
        vk = special_map[key]
    elif len(key) == 1 and "A" <= key <= "Z":
        vk = ord(key)
    else:
        raise ValueError(f"Unsupported key: {key}")

    return modifiers, vk


