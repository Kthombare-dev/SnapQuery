"""Cross-platform API calls to block screen capture/sharing detection."""
import sys
import ctypes

def block_window_from_capture(hwnd):
    """
    Exclude a window from screen capture/sharing where supported.
    
    Args:
        hwnd: Window handle (HWND on Windows)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            # WDA_EXCLUDED_FROM_CAPTURE = 0x11
            return user32.SetWindowDisplayAffinity(hwnd, 0x11) != 0
        except Exception as e:
            print(f"Error setting window display affinity: {e}")
            return False
    
    # Linux (X11/Wayland) - Direct equivalent not universally available
    # Wayland provides better isolation by default.
    return False

def unblock_window_from_capture(hwnd):
    """
    Remove window from capture exclusion list.
    
    Args:
        hwnd: Window handle (HWND on Windows)
    
    Returns:
        bool: True if successful
    """
    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            return user32.SetWindowDisplayAffinity(hwnd, 0) != 0
        except Exception as e:
            print(f"Error removing window display affinity: {e}")
            return False
    return False

def get_window_handle(qwidget):
    """
    Get native window handle from a QWidget.
    
    Args:
        qwidget: PyQt6 QWidget instance
    
    Returns:
        int: Window handle or 0 if failed
    """
    try:
        if hasattr(qwidget, 'winId'):
            return int(qwidget.winId())
        elif hasattr(qwidget, 'effectiveWinId'):
            return int(qwidget.effectiveWinId())
        else:
            window = qwidget.window()
            if window and hasattr(window, 'winId'):
                return int(window.winId())
        return 0
    except Exception as e:
        print(f"Error getting window handle: {e}")
        return 0

def is_windows_version_supported():
    """
    Check if Windows version supports SetWindowDisplayAffinity.
    """
    if sys.platform != "win32":
        return False
    return True # Support for simplicity, handled by try/except in execution
