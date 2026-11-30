"""QuickTray satin surface and fluid navigation."""

from PySide6.QtCore import Qt, QRectF, QEvent
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import QWidget

from ui.design import Geometry, Timing, palette
from ui.materials import paint_surface, Surface
from ui.motion import MotionChannel, reduced_motion_enabled


class SatinPanel(QWidget):
    def __init__(self, tray):
        super().__init__()
        self.tray = tray
        self.setObjectName("satinPanel")

    def paintEvent(self, event):
        painter = QPainter(self)

        paint_surface(
            painter,
            QRectF(self.rect()),
            getattr(self.tray, "dark", True),
            radius=Geometry.TRAY_RADIUS,
            level=Surface.STRUCTURAL,
            opacity=0.90,
        )

        painter.end()


class FluidNavigation(QWidget):
    def __init__(self, tray):
        super().__init__(tray)
        self.tray = tray
        self.setObjectName("fluidNavigation")

        self.motion = MotionChannel(self, 0.0)
        self.motion.changed.connect(self.repaint_indicator)

    def repaint_indicator(self, value):
        self.update()

    def select(self, index):
        self.motion.set_reduced_motion(
            reduced_motion_enabled()
        )
        self.motion.animate(
            float(index),
            Timing.STANDARD,
        )

    def hideEvent(self, event):
        self.motion.jump(self.motion.target)
        super().hideEvent(event)

    def paintEvent(self, event):
        buttons = getattr(self.tray, "nav_buttons", [])

        if len(buttons) != 2:
            return

        first = QRectF(buttons[0].geometry())
        second = QRectF(buttons[1].geometry())

        t = self.motion.value

        rect = QRectF(
            first.x() + (second.x() - first.x()) * t,
            first.y() + (second.y() - first.y()) * t,
            first.width() +
            (second.width() - first.width()) * t,
            first.height() +
            (second.height() - first.height()) * t,
        ).adjusted(1, 1, -1, -1)

        dark = getattr(self.tray, "dark", True)
        colors = palette(dark)

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.selected))
        painter.drawRoundedRect(rect, 7, 7)
        painter.end()


from PySide6.QtWidgets import QStackedWidget


class ContentTransitionOverlay(QWidget):
    def __init__(self, parent):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.snapshot = None
        self.progress = 1.0

    def paintEvent(self, event):
        if self.snapshot is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        painter.setOpacity(1.0 - self.progress)
        painter.drawPixmap(
            QRectF(self.rect()),
            self.snapshot,
            QRectF(self.snapshot.rect()),
        )

        painter.end()


class FluidContentStack(QStackedWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.transition = MotionChannel(self, 1.0)
        self.overlay = ContentTransitionOverlay(self)
        self.overlay.hide()

        self.transition.changed.connect(
            self.update_transition
        )

    def cancel_transition(self):
        self.transition.jump(1.0)
        self.overlay.hide()
        self.overlay.snapshot = None

    def update_transition(self, value):
        self.overlay.progress = value

        if value >= 0.999:
            self.overlay.hide()
            self.overlay.snapshot = None
        else:
            self.overlay.update()

    def switch_animated(self, index):
        if index == self.currentIndex():
            return

        self.cancel_transition()

        if (
            reduced_motion_enabled()
            or not self.isVisible()
            or self.currentWidget() is None
        ):
            self.setCurrentIndex(index)
            return

        snapshot = self.grab()

        self.setCurrentIndex(index)

        if snapshot.isNull():
            return

        self.overlay.snapshot = snapshot
        self.overlay.progress = 0.0
        self.overlay.setGeometry(self.rect())
        self.overlay.raise_()
        self.overlay.show()

        self.transition.set_reduced_motion(False)
        self.transition.jump(0.0)
        self.transition.animate(1.0, 180)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "overlay"):
            self.cancel_transition()

    def hideEvent(self, event):
        if hasattr(self, "overlay"):
            self.cancel_transition()

        super().hideEvent(event)
