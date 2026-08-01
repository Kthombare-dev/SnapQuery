"""Click-through overlay window for stealth mode."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QFont
import sys


class StealthOverlay(QWidget):
    """Click-through overlay window that doesn't appear in screen shares."""
    
    closed = pyqtSignal()
    
    def __init__(self, message="SnapQuery Active", parent=None):
        super().__init__(parent)
        self.message = message
        self.click_through = True
        self._init_overlay()
    
    def _init_overlay(self):
        """Initialize the overlay window."""
        # Set window flags for maximum stealth
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput  # Click-through when enabled
        )
        
        # Make window transparent
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        
        # Set minimum size
        self.resize(300, 100)
        
        # Position in top-right corner
        screen = self.screen().availableGeometry()
        self.move(screen.width() - 320, 20)
        
        if not self.click_through:
            # Add a label if not click-through
            layout = QVBoxLayout()
            label = QLabel(self.message)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("""
                QLabel {
                    background-color: rgba(0, 0, 0, 180);
                    color: white;
                    border-radius: 10px;
                    padding: 10px;
                    font-size: 12px;
                }
            """)
            layout.addWidget(label)
            self.setLayout(layout)
    
    def paintEvent(self, event):
        """Paint the overlay."""
        if not self.click_through:
            with QPainter(self) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.fillRect(self.rect(), QColor(0, 0, 0, 0))
        else:
            # Fully transparent when click-through
            pass


    
    def set_click_through(self, enabled):
        """Enable/disable click-through mode."""
        self.click_through = enabled
        if enabled:
            self.setWindowFlags(
                Qt.WindowType.WindowStaysOnTopHint |
                Qt.WindowType.FramelessWindowHint |
                Qt.WindowType.Tool |
                Qt.WindowType.WindowTransparentForInput
            )
        else:
            self.setWindowFlags(
                Qt.WindowType.WindowStaysOnTopHint |
                Qt.WindowType.FramelessWindowHint |
                Qt.WindowType.Tool
            )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.show()
    
    def closeEvent(self, event):
        """Handle close event."""
        self.closed.emit()
        event.accept()

