"""Animated logo widget for SnapQuery.

Draws a minimal rotating arc that matches the dark glass theme.
"""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import QTimer, Qt, QSize
from PyQt6.QtGui import QPainter, QColor, QPen


class AnimatedLogo(QWidget):
    def __init__(self, size: QSize = QSize(22, 22), color: QColor | None = None, parent=None):
        super().__init__(parent)
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)  # ~60 FPS

        self._size = size
        self.setFixedSize(self._size)

        # Default color: steel blue matching buttons
        self._color = color or QColor(70, 130, 180)

        # Enable transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def _tick(self):
        self._angle = (self._angle + 5) % 360
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            w = self.width()
            h = self.height()
            r = min(w, h) - 2
            thickness = max(2, r // 8)

            # Outer faint ring
            pen_bg = QPen(QColor(255, 255, 255, 35))
            pen_bg.setWidth(thickness)
            painter.setPen(pen_bg)
            painter.drawArc(thickness, thickness, r - thickness, r - thickness, 0, 16 * 360)

            # Rotating arc (quarter ring)
            pen_fg = QPen(self._color)
            pen_fg.setWidth(thickness)
            pen_fg.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen_fg)

            span_degrees = 90
            start_angle = int((self._angle) * 16)
            span_angle = int(span_degrees * 16)
            painter.drawArc(thickness, thickness, r - thickness, r - thickness, start_angle, span_angle)




