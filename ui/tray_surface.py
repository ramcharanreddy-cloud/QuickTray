"""QuickTray satin surface and fluid navigation."""

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from ui.design import Geometry, Timing, palette
from ui.materials import Surface, paint_surface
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
            opacity=max(50, min(100, self.tray.settings.value("tray_opacity", 90, type=int))) / 100.0,
        )

        painter.end()


class FluidNavigation(QWidget):
    def __init__(self, tray):
        super().__init__(tray)
        self.tray = tray
        self.setObjectName("fluidNavigation")
        self.hovered_button = None

        self.motion = MotionChannel(self, 0.0)
        self.motion.changed.connect(self.repaint_indicator)

        self.feedback = [
            MotionChannel(self, 0.0),
            MotionChannel(self, 0.0),
        ]

        for channel in self.feedback:
            channel.changed.connect(self.repaint_indicator)

    def bind_buttons(self):
        for button in self.tray.nav_buttons:
            button.installEventFilter(self)
            button.pressed.connect(
                lambda b=button: self.sync_feedback(b, 90)
            )
            button.released.connect(
                lambda b=button: self.sync_feedback(b, 140)
            )

    def sync_feedback(self, button, duration):
        buttons = self.tray.nav_buttons

        if button not in buttons:
            return

        channel = self.feedback[buttons.index(button)]

        channel.set_reduced_motion(
            reduced_motion_enabled()
        )

        if not button.isEnabled() or not button.isVisible():
            target = 0.0
        elif button.isDown():
            target = 1.0
        elif self.hovered_button is button:
            target = 0.45
        else:
            target = 0.0

        channel.animate(target, duration)

    def reset_feedback(self):
        self.hovered_button = None

        for button in getattr(self.tray, "nav_buttons", []):
            button.setDown(False)

        for channel in self.feedback:
            channel.jump(0.0)

    def eventFilter(self, watched, event):
        buttons = getattr(self.tray, "nav_buttons", [])

        if watched in buttons:
            kind = event.type()
            channel = self.feedback[buttons.index(watched)]

            if kind == QEvent.Type.Enter:
                previous = self.hovered_button
                self.hovered_button = watched

                if previous is not None and previous is not watched:
                    self.sync_feedback(previous, 140)

                self.sync_feedback(watched, 120)

            elif kind == QEvent.Type.Leave:
                if self.hovered_button is watched:
                    self.hovered_button = None

                channel.set_reduced_motion(
                    reduced_motion_enabled()
                )
                channel.animate(0.0, 140)

            elif kind in (
                QEvent.Type.Hide,
                QEvent.Type.WindowDeactivate,
                QEvent.Type.UngrabMouse
            ):
                self.reset_feedback()

            elif kind == QEvent.Type.EnabledChange:
                if not watched.isEnabled():
                    watched.setDown(False)

                    if self.hovered_button is watched:
                        self.hovered_button = None

                    channel.jump(0.0)
                else:
                    self.sync_feedback(watched, 120)

        return super().eventFilter(watched, event)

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
        self.reset_feedback()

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

        for button, channel in zip(
            buttons, self.feedback
        ):
            alpha = int(30 * channel.value)

            if alpha <= 0:
                continue

            tone = 255 if dark else 0

            painter.setBrush(
                QColor(tone, tone, tone, alpha)
            )

            painter.drawRoundedRect(
                QRectF(button.geometry()).adjusted(
                    1, 1, -1, -1
                ),
                7, 7,
            )

        painter.end()


from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QStackedWidget,
)


class FluidContentStack(QStackedWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.fade = MotionChannel(self, 1.0)
        self.fade.changed.connect(self.update_fade)

        self.active_page = None
        self.active_effect = None

    def cancel_transition(self):
        self.fade.jump(1.0)
        self.clear_effect()

    def clear_effect(self):
        page = self.active_page

        self.active_page = None
        self.active_effect = None

        if page is not None:
            page.setGraphicsEffect(None)

    def update_fade(self, value):
        if self.active_effect is None:
            return

        if value >= 0.999:
            self.clear_effect()
        else:
            self.active_effect.setOpacity(value)

    def switch_animated(self, index):
        if index == self.currentIndex():
            return

        self.cancel_transition()

        page = self.widget(index)

        if page is None:
            return

        if (
            reduced_motion_enabled()
            or not self.isVisible()
            or page.graphicsEffect() is not None
        ):
            self.setCurrentIndex(index)
            return

        effect = QGraphicsOpacityEffect(page)
        effect.setOpacity(0.0)

        page.setGraphicsEffect(effect)

        self.active_page = page
        self.active_effect = effect

        self.setCurrentIndex(index)

        self.fade.set_reduced_motion(False)
        self.fade.jump(0.0)
        self.fade.animate(1.0, 180)

    def hideEvent(self, event):
        if hasattr(self, "fade"):
            self.cancel_transition()

        super().hideEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "fade"):
            self.cancel_transition()
