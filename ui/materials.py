"""Shared satin material utilities for QuickTray."""

from enum import Enum

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

from ui.design import Geometry, Material, palette


class Surface(Enum):
    CANVAS = 0
    QUIET = 1
    TACTILE = 2
    STRUCTURAL = 3
    FLOATING = 4


_HIGHLIGHTS = {
    Surface.CANVAS: 0,
    Surface.QUIET: 9,
    Surface.TACTILE: 18,
    Surface.STRUCTURAL: 28,
    Surface.FLOATING: 42,
}


def surface_color(dark, opacity=Material.SURFACE_ALPHA / 255):
    color = QColor(palette(dark).surface)
    color.setAlphaF(max(0.0, min(1.0, float(opacity))))
    return color


def satin_gradient(rect, dark, level=Surface.STRUCTURAL):
    rect = QRectF(rect)
    strength = _HIGHLIGHTS[level]

    gradient = QLinearGradient(
        rect.topLeft(),
        rect.bottomRight(),
    )

    gradient.setColorAt(
        0.0, QColor(255, 255, 255, strength)
    )
    gradient.setColorAt(
        0.48, QColor(255, 255, 255, 0)
    )
    gradient.setColorAt(
        1.0, QColor(0, 0, 0, strength // 2)
    )

    return gradient


def paint_surface(
    painter,
    rect,
    dark,
    radius=Geometry.TRAY_RADIUS,
    level=Surface.STRUCTURAL,
    opacity=Material.SURFACE_ALPHA / 255,
):
    if level == Surface.CANVAS:
        return

    rect = QRectF(rect)

    if rect.isEmpty():
        return

    radius = max(
        0.0,
        min(float(radius), rect.width() / 2, rect.height() / 2),
    )

    painter.save()

    try:
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing, True
        )

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.fillPath(path, surface_color(dark, opacity))
        painter.fillPath(path, satin_gradient(rect, dark, level))

        border = QColor(palette(dark).border)
        border.setAlpha(220 if level == Surface.FLOATING else 150)

        painter.setPen(QPen(border, Material.BORDER_WIDTH))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        edge = rect.adjusted(0.5, 0.5, -0.5, -0.5)

        if not edge.isEmpty():
            painter.drawRoundedRect(
                edge,
                max(0.0, radius - 0.5),
                max(0.0, radius - 0.5),
            )

    finally:
        painter.restore()
