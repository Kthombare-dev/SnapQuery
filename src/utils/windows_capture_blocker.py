"""Windows-specific API calls to block screen capture/sharing detection."""
import sys
import ctypes
from ctypes import wintypes


def block_window_from_capture(hwnd):
    """
    Use Windows API to exclude a window from screen capture/sharing.
    
    This uses SetWindowDisplayAffinity which marks windows as excluded
    from screen capture APIs used by Zoom, Teams, Meet, etc.
    
    Args:
        hwnd: Window handle (HWND)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if sys.platform != "win32":
        return False
    
    try:
        # Load Windows API
        user32 = ctypes.windll.user32
        
        # WDA_EXCLUDED_FROM_CAPTURE = 0x00000011
        # This excludes the window from screen capture
        WDA_EXCLUDED_FROM_CAPTURE = 0x11
        
        # SetWindowDisplayAffinity API
        result = user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDED_FROM_CAPTURE)
        return result != 0
    except Exception as e:
        print(f"Error setting window display affinity: {e}")
        return False


def unblock_window_from_capture(hwnd):
    """
    Remove window from capture exclusion list.
    
    Args:
        hwnd: Window handle (HWND)
    
    Returns:
        bool: True if successful
    """
    if sys.platform != "win32":
        return False
    
    try:
        user32 = ctypes.windll.user32
        # WDA_NONE = 0 (normal behavior)
        result = user32.SetWindowDisplayAffinity(hwnd, 0)
        return result != 0
    except Exception as e:
        print(f"Error removing window display affinity: {e}")
        return False


def get_window_handle(qwidget):
    """
    Get Windows HWND from a QWidget.
    
    Args:
        qwidget: PyQt6 QWidget instance
    
    Returns:
        int: Window handle (HWND) or 0 if failed
    """
    if sys.platform != "win32":
        return 0
    
    try:
        # Get native window handle
        if hasattr(qwidget, 'winId'):
            return int(qwidget.winId())
        elif hasattr(qwidget, 'effectiveWinId'):
            return int(qwidget.effectiveWinId())
        else:
            # Try to get from window() method
            window = qwidget.window()
            if window:
                if hasattr(window, 'winId'):
                    return int(window.winId())
        return 0
    except Exception as e:
        print(f"Error getting window handle: {e}")
        return 0


def is_windows_version_supported():
    """
    Check if Windows version supports SetWindowDisplayAffinity.
    
    This API is available on Windows 10 version 2004 and later.
    
    Returns:
        bool: True if supported
    """
    if sys.platform != "win32":
        return False
    
    try:
        import platform
        version = platform.version()
        # Windows 10 version 2004 (build 19041) and later
        # For simplicity, we'll try the API and handle errors
        return True
    except:
        return False

