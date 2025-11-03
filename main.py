"""Main entry point for SnapQuery application."""
import sys
from PyQt6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon
from PyQt6.QtGui import QIcon
from src.ui.main_window import MainWindow
from src.config.settings import ConfigManager
from src.utils.process_disguise import disguise_process_name, get_safe_process_name
from src.ui.app_icon import get_app_icon


def main():
    """Run the SnapQuery application."""
    app = QApplication(sys.argv)
    app.setApplicationName("SnapQuery")
    try:
        app.setWindowIcon(get_app_icon())
    except Exception:
        pass
    
    # Load configuration for stealth settings
    config = ConfigManager()
    stealth_config = config.get("stealth_mode", {})
    
    # Disguise process name if enabled
    if stealth_config.get("disguise_process_name", False):
        safe_name = get_safe_process_name()
        disguise_process_name(safe_name)
    
    # Check if system tray is needed (only if not hidden in stealth mode)
    hide_tray = stealth_config.get("hide_system_tray", False)
    if not hide_tray:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.critical(
                None,
                "System Tray",
                "System tray is not available on this system."
            )
            return
    
    # Create window (minimized by default, stays in background)
    window = MainWindow(show_window=False)
    
    # Keep application running even when window is hidden
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

