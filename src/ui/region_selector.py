"""Interactive region capture overlay for SnapQuery."""
from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen


class RegionSelector(QWidget):
    """Full-screen transparent overlay for selecting a screen region."""
    
    region_selected = pyqtSignal(int, int, int, int)
    cancelled = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        
        # Cover full virtual screen across all monitors
        try:
            screen_geo = QApplication.primaryScreen().virtualGeometry()
            self.setGeometry(screen_geo)
        except Exception:
            pass

        self._start_pos = None
        self._current_pos = None
        self._is_selecting = False

    def start_selection(self):
        """Show full screen overlay for region selection."""
        try:
            screen_geo = QApplication.primaryScreen().virtualGeometry()
            self.setGeometry(screen_geo)
        except Exception:
            pass
        self._start_pos = None
        self._current_pos = None
        self._is_selecting = False
        self.show()
        self.raise_()
        self.activateWindow()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._start_pos = event.globalPosition().toPoint()
            self._current_pos = self._start_pos
            self._is_selecting = True
            self.update()

    def mouseMoveEvent(self, event):
        if self._is_selecting:
            self._current_pos = event.globalPosition().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._is_selecting:
            self._is_selecting = False
            end_pos = event.globalPosition().toPoint()
            if self._start_pos:
                rect = QRect(self._start_pos, end_pos).normalized()
                self.hide()
                if rect.width() > 10 and rect.height() > 10:
                    self.region_selected.emit(rect.x(), rect.y(), rect.width(), rect.height())
                else:
                    self.cancelled.emit()
            else:
                self.hide()
                self.cancelled.emit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            self.cancelled.emit()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            # Dim background with translucent dark mask
            painter.fillRect(self.rect(), QColor(0, 0, 0, 110))
            
            if self._is_selecting and self._start_pos and self._current_pos:
                rect = QRect(self._start_pos, self._current_pos).normalized()
                # Clear selection rectangle area
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
                painter.fillRect(rect, QColor(0, 0, 0, 0))
                
                # Draw border around selection
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                pen = QPen(QColor(70, 130, 180), 2, Qt.PenStyle.SolidLine)
                painter.setPen(pen)
                painter.drawRect(rect)
