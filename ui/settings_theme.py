"""QuickTray visual theme selection components."""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication, QSizePolicy, QToolButton
)
from ui.motion import MotionChannel, reduced_motion_enabled
from ui.design import Timing, Typography


def draw_theme_preview(p, rect, kind, palette):
    from PySide6.QtGui import QPainterPath

    p.save()

    p.translate(rect.topLeft())
    p.scale(rect.width() / 140, rect.height() / 76)

    clip = QPainterPath()
    clip.addRoundedRect(
        QRectF(0, 0, 140, 76), 6, 6
    )

    p.setClipPath(clip)

    def scene(dark):
        c = palette(dark)

        accent = QColor(
            "#9980f6" if dark else "#5842e1"
        )

        p.setPen(Qt.PenStyle.NoPen)

        p.fillRect(
            QRectF(0, 0, 140, 76),
            QColor("#18191c" if dark else "#e6e8ed")
        )

        # Miniature tray surface.
        p.setBrush(QColor(c.surface))
        p.setPen(QPen(QColor(c.border), 0.8))

        p.drawRoundedRect(
            QRectF(10, 12, 120, 52), 7, 7
        )

        # Toolbar.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)

        p.drawRoundedRect(
            QRectF(17, 18, 10, 10), 3, 3
        )

        p.setBrush(QColor(c.selected))

        p.drawRoundedRect(
            QRectF(33, 18, 27, 10), 3, 3
        )

        p.setBrush(QColor(c.muted))

        for x in (67, 79, 91, 115):
            p.drawRoundedRect(
                QRectF(x, 21, 6, 4), 1, 1
            )

        # Content cards.
        for x in (17, 44, 71, 98):
            p.setBrush(QColor(c.card))

            p.drawRoundedRect(
                QRectF(x, 35, 23, 22), 3, 3
            )

            p.setBrush(QColor(c.selected))

            p.drawRoundedRect(
                QRectF(x + 5, 39, 13, 9), 2, 2
            )

            p.setBrush(QColor(c.muted))

            p.drawRoundedRect(
                QRectF(x + 5, 51, 13, 2), 1, 1
            )

    if kind == "system":
        p.save()

        p.setClipRect(
            QRectF(0, 0, 70, 76),
            Qt.ClipOperation.IntersectClip
        )

        scene(True)
        p.restore()

        p.save()

        p.setClipRect(
            QRectF(70, 0, 70, 76),
            Qt.ClipOperation.IntersectClip
        )

        scene(False)
        p.restore()

    else:
        scene(kind == "dark")

    p.restore()


class ThemeCard(QToolButton):
    def __init__(self, tray, palette, text, kind):
        super().__init__()
        self._tray = tray
        self._palette = palette

        self.kind = kind

        self.setText(text)
        self.setAccessibleName(text + " theme")
        self.setObjectName("visualChoice")
        self.setCheckable(True)

        self.setMinimumWidth(104)
        self.setFixedHeight(112)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.selection = MotionChannel(self, 0.0)
        self.hover = MotionChannel(self, 0.0)
        self.scale = MotionChannel(self, 1.0)

        for channel in (
            self.selection,
            self.hover,
            self.scale
        ):
            channel.changed.connect(
                lambda _: self.update()
            )

        self.toggled.connect(self.sync_selection)
        self.pressed.connect(self.sync_motion)
        self.released.connect(self.sync_motion)

    def sync_selection(self, checked):
        self.selection.set_reduced_motion(
            reduced_motion_enabled()
        )

        self.selection.animate(
            float(checked), Timing.STANDARD
        )

    def sync_motion(self):
        reduced = reduced_motion_enabled()
        pressed = self.isDown() and self.isEnabled()
        hovered = self.underMouse() and self.isEnabled()

        self.hover.set_reduced_motion(reduced)
        self.scale.set_reduced_motion(reduced)

        self.hover.animate(
            float(hovered), Timing.HOVER
        )

        self.scale.animate(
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

    def hideEvent(self, event):
        self.hover.jump(0.0)
        self.scale.jump(1.0)
        self.selection.jump(
            float(self.isChecked())
        )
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
        from PySide6.QtGui import QFont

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

            progress = self.selection.value

            rect = QRectF(self.rect()).adjusted(
                2, 2, -2, -2
            )

            background = blend(
                c.card,
                c.hover,
                self.hover.value * 0.45
            )

            background = blend(
                background,
                accent,
                progress * 0.10
            )

            border = blend(
                c.border, accent, progress
            )

            p.save()

            center = rect.center()

            p.translate(center)
            p.scale(
                self.scale.value,
                self.scale.value
            )
            p.translate(-center)

            p.setBrush(background)

            p.setPen(QPen(
                border, 1 + progress
            ))

            p.drawRoundedRect(rect, 8, 8)

            preview_width = min(
                rect.width() - 16, 140
            )

            preview_height = (
                preview_width * 76 / 140
            )

            preview_rect = QRectF(
                rect.center().x() - preview_width / 2,
                rect.top() + 8,
                preview_width,
                preview_height
            )

            draw_theme_preview(
                p, preview_rect, self.kind, self._palette
            )

            font = QFont()

            font.setFamilies([
                Typography.FAMILY,
                Typography.FALLBACK
            ])

            font.setPixelSize(12)

            font.setWeight(
                QFont.Weight.DemiBold
                if self.isChecked()
                else QFont.Weight.Medium
            )

            p.setFont(font)

            p.setPen(blend(
                c.foreground, accent, progress
            ))

            p.drawText(
                QRectF(
                    rect.left(),
                    rect.bottom() - 22,
                    rect.width(),
                    18
                ),
                Qt.AlignmentFlag.AlignCenter,
                self.text()
            )

            p.restore()

            if self.hasFocus() and self.property(
                "keyboardFocus"
            ):
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(accent, 1.5))

                p.drawRoundedRect(
                    rect.adjusted(-1, -1, 1, 1),
                    9, 9
                )

        finally:
            p.end()
