"""Cross-platform global hotkey manager."""
from __future__ import annotations
import sys
from typing import Callable, Dict, Tuple
from PyQt6.QtCore import QObject

# Windows implementation using WinAPI
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    from PyQt6.QtCore import QAbstractNativeEventFilter, QAbstractEventDispatcher

    class _WinHotkeyFilter(QAbstractNativeEventFilter):
        def __init__(self, id_to_callback: Dict[int, Callable[[], None]]):
            super().__init__()
            self.id_to_callback = id_to_callback

        def nativeEventFilter(self, event_type: bytes, message: int) -> Tuple[bool, int]:
            if event_type != b"windows_generic_MSG":
                return False, 0
            try:
                msg = MSG.from_address(int(message))
                if msg.message == 0x0312: # WM_HOTKEY
                    hotkey_id = int(msg.wParam)
                    callback = self.id_to_callback.get(hotkey_id)
                    if callback:
                        callback()
                        return True, 0
            except Exception:
                pass
            return False, 0

    class MSG(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("message", wintypes.UINT),
            ("wParam", wintypes.WPARAM),
            ("lParam", wintypes.LPARAM),
            ("time", wintypes.DWORD),
            ("pt", wintypes.POINT),
        ]

# Linux implementation using pynput
if sys.platform != "win32":
    try:
        from pynput import keyboard
    except ImportError:
        keyboard = None

class GlobalHotkeyManager(QObject):
    """Registers and manages global hotkeys across platforms."""

    def __init__(self):
        super().__init__()
        self._id_to_callback: Dict[int, Callable[[], None]] = {}
        self._registered: Dict[str, Any] = {}
        
        if sys.platform == "win32":
            self._next_id = 1
            self._win_registered: Dict[Tuple[int, int], int] = {}
            self._user32 = ctypes.windll.user32
            self._filter = _WinHotkeyFilter(self._id_to_callback)
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, self._install_win_filter)
        else:
            self._listener = None
            self._hotkeys = {}

    def _install_win_filter(self):
        from PyQt6.QtCore import QAbstractEventDispatcher
        dispatcher = QAbstractEventDispatcher.instance()
        if dispatcher:
            dispatcher.installNativeEventFilter(self._filter)

    def register(self, shortcut: str, callback: Callable[[], None]) -> bool:
        """Register a global hotkey."""
        if sys.platform == "win32":
            return self._register_windows(shortcut, callback)
        else:
            return self._register_linux(shortcut, callback)

    def _register_windows(self, shortcut: str, callback: Callable[[], None]) -> bool:
        try:
            modifiers, vk = self._parse_win_shortcut(shortcut)
            key = (modifiers, vk)
            if key in self._win_registered:
                return True
            hotkey_id = self._next_id
            self._next_id += 1
            if self._user32.RegisterHotKey(None, hotkey_id, modifiers, vk):
                self._id_to_callback[hotkey_id] = callback
                self._win_registered[key] = hotkey_id
                return True
            return False
        except Exception:
            return False

    def _register_linux(self, shortcut: str, callback: Callable[[], None]) -> bool:
        if keyboard is None:
            print("Linux Hotkeys: pynput not installed. Run 'pip install pynput'.")
            return False
        
        # pynput uses <ctrl>+s format
        linux_shortcut = shortcut.lower().replace("ctrl", "<ctrl>").replace("shift", "<shift>").replace("alt", "<alt>")
        self._hotkeys[linux_shortcut] = callback
        
        if self._listener:
            self._listener.stop()
            
        self._listener = keyboard.GlobalHotKeys(self._hotkeys)
        self._listener.start()
        return True

    def unregister_all(self):
        if sys.platform == "win32":
            for (modifiers, vk), hotkey_id in list(self._win_registered.items()):
                self._user32.UnregisterHotKey(None, hotkey_id)
        elif hasattr(self, '_listener') and self._listener:
            self._listener.stop()

    def _parse_win_shortcut(self, shortcut: str) -> Tuple[int, int]:
        # Minimal extraction of the original Win-specific parsing for internal use
        MOD_CONTROL = 0x0002
        MOD_SHIFT = 0x0004
        MOD_ALT = 0x0001
        
        parts = [p.strip().upper() for p in shortcut.split("+")]
        modifiers = 0
        vk = 0
        for p in parts:
            if p in ("CTRL", "CONTROL"): modifiers |= MOD_CONTROL
            elif p == "SHIFT": modifiers |= MOD_SHIFT
            elif p == "ALT": modifiers |= MOD_ALT
            elif len(p) == 1: vk = ord(p)
            elif p == "ENTER": vk = 0x0D
            elif p == "ESC": vk = 0x1B
            elif p == "F1": vk = 0x70
            elif p == "LEFT": vk = 0x25
            elif p == "UP": vk = 0x26
            elif p == "RIGHT": vk = 0x27
            elif p == "DOWN": vk = 0x28
        return modifiers, vk

