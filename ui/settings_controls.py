"""Reusable animated settings controls."""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication, QAbstractButton, QPushButton
)
from ui.motion import MotionChannel, reduced_motion_enabled
from ui.design import Timing, Typography
from PySide6.QtWidgets import (
    QSlider, QStyle, QStyleOptionSlider
)


class Switch(QAbstractButton):
    def __init__(self, tray, checked=False):
        super().__init__()
        self._tray = tray

        from ui.motion import MotionChannel

        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(44, 32)
        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.thumb_motion = MotionChannel(
            self, float(checked)
        )
        self.track_motion = MotionChannel(
            self, float(checked)
        )
        self.press_motion = MotionChannel(
            self, 12.0
        )
        self.hover_motion = MotionChannel(
            self, 0.0
        )

        for channel in (
            self.thumb_motion,
            self.track_motion,
            self.press_motion,
            self.hover_motion
        ):
            channel.changed.connect(
                lambda _: self.update()
            )

        self.toggled.connect(self.animate)
        self.pressed.connect(self.sync_motion)
        self.released.connect(self.sync_motion)

    @property
    def position(self):
        return self.thumb_motion.value

    @position.setter
    def position(self, value):
        self.thumb_motion.jump(float(value))
        self.track_motion.jump(float(value))

    def animate(self, checked):
        from ui.motion import reduced_motion_enabled

        reduced = reduced_motion_enabled()

        self.thumb_motion.set_reduced_motion(reduced)
        self.track_motion.set_reduced_motion(reduced)

        self.thumb_motion.animate(
            float(checked), 200
        )
        self.track_motion.animate(
            float(checked), 160
        )

    def sync_motion(self):
        from ui.motion import reduced_motion_enabled

        reduced = reduced_motion_enabled()
        pressed = self.isDown() and self.isEnabled()
        hovered = self.underMouse() and self.isEnabled()

        self.press_motion.set_reduced_motion(reduced)
        self.hover_motion.set_reduced_motion(reduced)

        self.press_motion.animate(
            15.0 if pressed and not reduced else 12.0,
            90 if pressed else 140
        )

        self.hover_motion.animate(
            1.0 if hovered or pressed else 0.0,
            90 if pressed else 120
        )

    def enterEvent(self, event):
        super().enterEvent(event)
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.sync_motion()

    def changeEvent(self, event):
        super().changeEvent(event)

        from PySide6.QtCore import QEvent

        if (
            event.type() == QEvent.Type.EnabledChange
            and hasattr(self, "press_motion")
        ):
            self.sync_motion()

    def hideEvent(self, event):
        self.press_motion.jump(12.0)
        self.hover_motion.jump(0.0)
        self.position = float(self.isChecked())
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
        p = QPainter(self)

        try:
            p.setRenderHint(
                QPainter.RenderHint.Antialiasing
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

            accent = QColor(
                "#9980f6" if dark else "#5842e1"
            )

            def blend(a, b, progress):
                a = QColor(a)
                b = QColor(b)

                return QColor(
                    round(a.red() +
                          (b.red() - a.red()) * progress),
                    round(a.green() +
                          (b.green() - a.green()) * progress),
                    round(a.blue() +
                          (b.blue() - a.blue()) * progress)
                )

            if not self.isEnabled():
                p.setOpacity(0.45)

            p.setPen(Qt.PenStyle.NoPen)

            hover = self.hover_motion.value

            if hover > 0 and self.isEnabled():
                p.setBrush(
                    QColor(128, 128, 128, round(24 * hover))
                )
                p.drawRoundedRect(
                    QRectF(0, 0, 44, 32), 12, 12
                )

            progress = self.track_motion.value

            track_color = blend(
                "#383a3e" if dark else "#d1d5db",
                accent,
                progress
            )

            border_color = blend(
                "#505156" if dark else "#c7c9cf",
                accent,
                progress
            )

            p.setPen(QPen(border_color, 1))
            p.setBrush(track_color)

            p.drawRoundedRect(
                QRectF(5.5, 6.5, 33, 19),
                9.5, 9.5
            )

            size = self.press_motion.value
            center_x = (
                15 + 14 * self.thumb_motion.value
            )

            p.setPen(Qt.PenStyle.NoPen)

            p.setBrush(blend(
                "#b6b7be" if dark else "#ffffff",
                "#ffffff",
                progress
            ))

            p.drawEllipse(QRectF(
                center_x - size / 2,
                16 - size / 2,
                size,
                size
            ))

            if self.hasFocus() and self.property(
                "keyboardFocus"
            ):
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(accent, 2))
                p.drawRoundedRect(
                    QRectF(1, 1, 42, 30), 11, 11
                )

        finally:
            p.end()


class SettingsButton(QPushButton):
    def __init__(self, tray, palette, text, primary=False):
        super().__init__(text)
        self._tray = tray
        self._palette = palette

        from ui.motion import MotionChannel

        self.primary = primary

        self.setObjectName(
            "primaryButton" if primary
            else "capsuleButton"
        )

        self.setFixedHeight(32)
        self.setMinimumWidth(64)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.hover_motion = MotionChannel(self, 0.0)
        self.press_motion = MotionChannel(self, 0.0)
        self.scale_motion = MotionChannel(self, 1.0)

        for channel in (
            self.hover_motion,
            self.press_motion,
            self.scale_motion
        ):
            channel.changed.connect(
                lambda _: self.update()
            )

        self.pressed.connect(self.sync_motion)
        self.released.connect(self.sync_motion)

    def sync_motion(self):
        reduced = reduced_motion_enabled()

        enabled = self.isEnabled()
        pressed = enabled and self.isDown()
        hovered = enabled and self.underMouse()

        for channel in (
            self.hover_motion,
            self.press_motion,
            self.scale_motion
        ):
            channel.set_reduced_motion(reduced)

        self.hover_motion.animate(
            float(hovered),
            Timing.HOVER
        )

        self.press_motion.animate(
            float(pressed),
            Timing.PRESS if pressed
            else Timing.RELEASE
        )

        self.scale_motion.animate(
            0.97 if pressed and not reduced
            else 1.0,
            Timing.PRESS if pressed
            else Timing.RELEASE
        )

    def enterEvent(self, event):
        super().enterEvent(event)
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.sync_motion()

    def changeEvent(self, event):
        super().changeEvent(event)

        from PySide6.QtCore import QEvent

        if (
            event.type() == QEvent.Type.EnabledChange
            and hasattr(self, "hover_motion")
        ):
            self.sync_motion()

    def hideEvent(self, event):
        self.hover_motion.jump(0.0)
        self.press_motion.jump(0.0)
        self.scale_motion.jump(1.0)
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

            accent = QColor(
                "#9980f6" if dark else "#5842e1"
            )

            def blend(a, b, progress):
                a = QColor(a)
                b = QColor(b)

                return QColor(
                    round(a.red() +
                          (b.red() - a.red()) * progress),
                    round(a.green() +
                          (b.green() - a.green()) * progress),
                    round(a.blue() +
                          (b.blue() - a.blue()) * progress)
                )

            enabled = self.isEnabled()

            rect = QRectF(self.rect()).adjusted(
                1, 1, -1, -1
            )

            hover = self.hover_motion.value
            press = self.press_motion.value

            if not enabled:
                background = QColor(c.surface)
                border = QColor(c.border)
                foreground = QColor(c.muted)
                painter.setOpacity(0.45)

            elif self.property("destructive"):
                warning = QColor(
                    "#f08b93" if dark
                    else "#b42335"
                )

                background = blend(
                    c.surface,
                    warning,
                    0.05 + hover * 0.10
                )

                background = blend(
                    background,
                    warning,
                    press * 0.12
                )

                border = blend(
                    c.border,
                    warning,
                    0.35 + hover * 0.40
                )

                foreground = warning

            elif self.primary:
                background = blend(
                    accent,
                    "#ffffff",
                    hover * 0.10
                )

                background = blend(
                    background,
                    "#000000",
                    press * 0.12
                )

                border = QColor(background)

                foreground = QColor(
                    "#17141f" if dark else "#ffffff"
                )

            else:
                background = blend(
                    c.surface,
                    c.hover,
                    hover
                )

                background = blend(
                    background,
                    c.selected,
                    press
                )

                border = QColor(c.border)
                foreground = QColor(c.foreground)

            painter.save()

            center = rect.center()

            painter.translate(center)

            painter.scale(
                self.scale_motion.value,
                self.scale_motion.value
            )

            painter.translate(-center)

            painter.setPen(QPen(border, 1))
            painter.setBrush(background)
            painter.drawRoundedRect(rect, 7, 7)

            font = QFont()
            font.setFamilies([
                Typography.FAMILY,
                Typography.FALLBACK
            ])

            font.setPixelSize(12)
            font.setWeight(QFont.Weight.Medium)

            painter.setFont(font)
            painter.setPen(foreground)

            text_rect = rect.adjusted(
                10, 0, -10, 0
            )

            text = QFontMetrics(font).elidedText(
                self.text(),
                Qt.TextElideMode.ElideRight,
                max(0, int(text_rect.width()))
            )

            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignCenter,
                text
            )

            painter.restore()

            if (
                enabled
                and self.hasFocus()
                and self.property("keyboardFocus")
            ):
                painter.setBrush(
                    Qt.BrushStyle.NoBrush
                )

                painter.setPen(QPen(accent, 2))

                painter.drawRoundedRect(
                    rect.adjusted(1, 1, -1, -1),
                    6, 6
                )

        finally:
            painter.end()


class OpacitySlider(QSlider):
    def __init__(self, tray, palette):
        super().__init__(
            Qt.Orientation.Horizontal
        )

        self._tray = tray
        self._palette = palette

        self.setObjectName("opacitySlider")
        self.setAccessibleName("Tray opacity")
        self.setRange(50, 100)
        self.setSingleStep(1)
        self.setPageStep(5)
        self.setTracking(True)
        self.setFixedHeight(32)
        self.setMinimumWidth(100)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.thumb_motion = MotionChannel(
            self, 1.0
        )

        self.thumb_motion.changed.connect(
            lambda _: self.update()
        )

        self.sliderPressed.connect(
            self.sync_motion
        )

        self.sliderReleased.connect(
            self.sync_motion
        )

    def sync_motion(self):
        reduced = reduced_motion_enabled()

        self.thumb_motion.set_reduced_motion(
            reduced
        )

        if reduced:
            target = 1.0
        elif self.isSliderDown():
            target = 1.20
        elif self.underMouse():
            target = 1.10
        else:
            target = 1.0

        self.thumb_motion.animate(
            target,
            Timing.PRESS
            if self.isSliderDown()
            else Timing.RELEASE
        )

    def enterEvent(self, event):
        super().enterEvent(event)
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.sync_motion()

    def hideEvent(self, event):
        self.thumb_motion.jump(1.0)
        super().hideEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)

        try:
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            dark = self._tray.dark
            c = self._palette(dark)

            accent = QColor(
                "#9980f6" if dark
                else "#5842e1"
            )

            option = QStyleOptionSlider()
            self.initStyleOption(option)

            handle = self.style().subControlRect(
                QStyle.ComplexControl.CC_Slider,
                option,
                QStyle.SubControl.SC_SliderHandle,
                self
            )

            center = QRectF(handle).center().x()

            left = 12.0
            right = self.width() - 12.0
            y = self.height() / 2

            center = max(
                left, min(right, center)
            )

            track = QRectF(
                left,
                y - 4.5,
                right - left,
                9
            )

            painter.setPen(Qt.PenStyle.NoPen)

            painter.setBrush(QColor(
                "#383a3e" if dark
                else "#d1d5db"
            ))

            painter.drawRoundedRect(
                track, 4.5, 4.5
            )

            painter.setBrush(accent)

            filled = QRectF(
                left,
                y - 4.5,
                max(0.0, center - left),
                9
            )

            painter.drawRoundedRect(
                filled, 4.5, 4.5
            )

            diameter = (
                20 * self.thumb_motion.value
            )

            thumb = QRectF(
                center - diameter / 2,
                y - diameter / 2,
                diameter,
                diameter
            )

            painter.setBrush(QColor(
                "#f5f5fa" if dark
                else "#ffffff"
            ))

            painter.setPen(
                QPen(QColor(c.border), 1)
            )

            painter.drawEllipse(thumb)

            if self.hasFocus():
                painter.setBrush(
                    Qt.BrushStyle.NoBrush
                )

                painter.setPen(QPen(accent, 1.5))

                painter.drawRoundedRect(
                    QRectF(self.rect()).adjusted(
                        1, 1, -1, -1
                    ),
                    7, 7
                )

        finally:
            painter.end()
