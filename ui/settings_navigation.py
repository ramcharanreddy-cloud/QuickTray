"""QuickTray settings navigation component."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QPushButton

from ui.design import Timing, Typography
from ui.motion import MotionChannel, reduced_motion_enabled


class NavigationButton(QPushButton):
    def __init__(self, title, tray, palette, navigation, side, selection_motion):
        super().__init__(title)
        self._tray = tray
        self._palette = palette
        self._navigation = navigation
        self._side = side
        self._selection_motion = selection_motion

        self.hover_motion = MotionChannel(self, 0.0)
        self.press_motion = MotionChannel(self, 1.0)
        self.label_motion = MotionChannel(self, 0.0)

        for channel in (
            self.hover_motion,
            self.press_motion,
            self.label_motion
        ):
            channel.changed.connect(
                lambda _: self.update()
            )

        self.pressed.connect(self.sync_motion)
        self.released.connect(self.sync_motion)
        self.toggled.connect(self.sync_label)

    def sync_label(self, checked):
        self.label_motion.set_reduced_motion(
            reduced_motion_enabled()
        )
        self.label_motion.animate(
            float(checked), Timing.RELEASE
        )

    def sync_motion(self):
        reduced = reduced_motion_enabled()

        self.hover_motion.set_reduced_motion(reduced)
        self.press_motion.set_reduced_motion(reduced)

        pressed = self.isDown() and self.isEnabled()
        hovered = self.underMouse() and self.isEnabled()

        self.hover_motion.animate(
            1.0 if hovered or pressed else 0.0,
            Timing.PRESS if pressed else Timing.HOVER
        )

        self.press_motion.animate(
            0.97 if pressed and not reduced else 1.0,
            Timing.PRESS if pressed else Timing.RELEASE
        )

    def enterEvent(self, event):
        super().enterEvent(event)
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.sync_motion()

    def hideEvent(self, event):
        self.hover_motion.jump(0.0)
        self.press_motion.jump(1.0)
        self.label_motion.jump(float(self.isChecked()))
        super().hideEvent(event)

    def focusInEvent(self, event):
        self.setProperty(
            "keyboardFocus",
            event.reason() in (
                Qt.FocusReason.TabFocusReason,
                Qt.FocusReason.BacktabFocusReason,
                Qt.FocusReason.ShortcutFocusReason
            )
        )
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        self.setProperty("keyboardFocus", False)
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, event):
        from PySide6.QtGui import QFont, QFontMetrics

        painter = QPainter(self)

        try:
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform
            )

            dark = (
                self._tray.theme == "dark" or
                (
                    self._tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            c = self._palette(dark)
            accent = "#9980f6" if dark else "#5842e1"

            rect = QRectF(self.rect()).adjusted(
                1, 1, -1, -1
            )

            painter.setPen(Qt.PenStyle.NoPen)

            # Animated hover surface.
            hover = self.hover_motion.value

            if hover > 0:
                color = QColor(c.hover)
                color.setAlphaF(hover * 0.75)
                painter.setBrush(color)
                painter.drawRoundedRect(rect, 7, 7)

            # One selection surface shared by all rows.
            index = self._navigation.id(self)
            pitch = self.height() + self._side.spacing()

            offset = (
                self._selection_motion.value - index
            ) * pitch

            selected_rect = rect.translated(
                0, offset
            )

            painter.setBrush(QColor(c.selected))
            painter.drawRoundedRect(
                selected_rect, 7, 7
            )

            # Independent keyboard focus.
            if self.hasFocus() and self.property(
                "keyboardFocus"
            ):
                painter.setBrush(
                    Qt.BrushStyle.NoBrush
                )
                painter.setPen(
                    QPen(QColor(accent), 2)
                )
                painter.drawRoundedRect(
                    rect.adjusted(1, 1, -1, -1),
                    6, 6
                )

            # Press feedback without changing hit targets.
            painter.save()

            center = rect.center()
            painter.translate(center)
            painter.scale(
                self.press_motion.value,
                self.press_motion.value
            )
            painter.translate(-center)

            progress = self.label_motion.value

            muted = QColor(c.muted)
            foreground = QColor(c.foreground)

            color = QColor(
                round(muted.red() +
                      (foreground.red() -
                       muted.red()) * progress),
                round(muted.green() +
                      (foreground.green() -
                       muted.green()) * progress),
                round(muted.blue() +
                      (foreground.blue() -
                       muted.blue()) * progress)
            )

            icon_rect = QRectF(
                8,
                (self.height() - 16) / 2,
                16, 16
            )

            self.icon().paint(
                painter,
                icon_rect.toAlignedRect(),
                Qt.AlignmentFlag.AlignCenter
            )

            font = QFont()
            font.setFamilies([
                Typography.FAMILY,
                Typography.FALLBACK
            ])
            font.setPixelSize(
                Typography.NAVIGATION
            )
            font.setWeight(
                QFont.Weight.DemiBold
                if self.isChecked()
                else QFont.Weight.Normal
            )

            painter.setFont(font)
            painter.setPen(color)

            # 8px gap after the 16px icon.
            text_rect = QRectF(
                32, 0,
                max(0, self.width() - 36),
                self.height()
            )

            text = QFontMetrics(font).elidedText(
                self.text(),
                Qt.TextElideMode.ElideRight,
                int(text_rect.width())
            )

            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignLeft |
                Qt.AlignmentFlag.AlignVCenter,
                text
            )

            painter.restore()

        finally:
            painter.end()
