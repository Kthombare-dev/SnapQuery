"""Programmatically generated application icon (favicon-like) for SnapQuery.

Creates a QIcon with a dark circular badge and a steel-blue arc, matching the
glass theme without requiring binary assets on disk.
"""
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen
from PyQt6.QtCore import Qt, QRect
try:
    from PyQt6.QtSvg import QSvgRenderer
except Exception:
    QSvgRenderer = None  # Fallback will be used
from pathlib import Path


def _render_pixmap(size: int = 128) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    with QPainter(pm) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background circle (dark glass-like)
        bg = QColor(15, 15, 20, 240)
        pen_bg = QPen(QColor(255, 255, 255, 30))
        pen_bg.setWidth(max(2, size // 64))
        painter.setPen(pen_bg)
        painter.setBrush(bg)
        margin = size // 16
        painter.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)

        # Foreground arc (steel blue)
        arc_color = QColor(70, 130, 180)
        pen_arc = QPen(arc_color)
        pen_arc.setWidth(max(6, size // 16))
        pen_arc.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_arc)
        rect_margin = margin + size // 16
        rect = (rect_margin, rect_margin, size - 2 * rect_margin, size - 2 * rect_margin)
        # Draw a 120-degree arc (like a scanning arc)
        painter.drawArc(*rect, 45 * 16, 120 * 16)

    return pm


def get_app_icon() -> QIcon:
    # Try to render from SVG if available
    svg_path = Path(__file__).resolve().parents[2] / "assets" / "icons" / "app.svg"
    sizes = (256, 128, 64, 32, 24, 16)
    icon = QIcon()
    if QSvgRenderer is not None and svg_path.exists():
        try:
            renderer = QSvgRenderer(str(svg_path))
            for s in sizes:
                pm = QPixmap(s, s)
                pm.fill(Qt.GlobalColor.transparent)
                if renderer.isValid():
                    with QPainter(pm) as painter:
                        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                        renderer.render(painter, QRect(0, 0, s, s))
                    icon.addPixmap(pm)
        except Exception:
            # Fallback to programmatic icon
            for s in sizes:
                icon.addPixmap(_render_pixmap(s))
        return icon
    # Fallback: programmatic icon
    for s in sizes:
        icon.addPixmap(_render_pixmap(s))
    return icon



