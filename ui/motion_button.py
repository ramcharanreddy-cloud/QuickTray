"""Event-driven toolbar microinteractions."""

from PySide6.QtCore import Qt, QRectF, QSize, QEvent
from PySide6.QtGui import QPainter, QColor, QPen, QIcon
from PySide6.QtWidgets import QPushButton

from ui.motion import MotionChannel, reduced_motion_enabled


class MotionButton(QPushButton):
    def __init__(self, tray, logo=False):
        super().__init__()

        self.tray = tray
        self.logo = logo
        self.pointer_inside = False
        self.keyboard_focus = False

        self.highlight = MotionChannel(self, 0.0)
        self.scale = MotionChannel(self, 1.0)

        self.highlight.changed.connect(
            lambda _: self.update()
        )
        self.scale.changed.connect(
            lambda _: self.update()
        )

        self.pressed.connect(self.sync_motion)
        self.released.connect(self.sync_motion)

    def sync_motion(self):
        reduced = reduced_motion_enabled()

        self.highlight.set_reduced_motion(reduced)
        self.scale.set_reduced_motion(reduced)

        if not self.isEnabled() or not self.isVisible():
            highlight, scale, duration = 0.0, 1.0, 120

        elif self.isDown():
            highlight = 1.0
            scale = 0.94 if self.logo else 0.91
            duration = 90

        elif self.pointer_inside:
            highlight = 0.65
            scale = 1.06 if self.logo else 1.0
            duration = 120

        else:
            highlight, scale, duration = 0.0, 1.0, 120

        self.highlight.animate(highlight, duration)

        self.scale.animate(
            1.0 if reduced else scale,
            90 if self.isDown()
            else 180 if self.logo and self.pointer_inside
            else 140
        )

    def reset_interaction(self):
        self.pointer_inside = False
        self.setDown(False)
        self.highlight.jump(0.0)
        self.scale.jump(1.0)
        self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.pointer_inside = True
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.pointer_inside = False
        self.sync_motion()

    def mousePressEvent(self, event):
        self.keyboard_focus = False
        self.pointer_inside = self.rect().contains(
            event.position().toPoint()
        )
        super().mousePressEvent(event)
        self.sync_motion()
        self.update()

    def mouseReleaseEvent(self, event):
        self.pointer_inside = self.rect().contains(
            event.position().toPoint()
        )
        super().mouseReleaseEvent(event)

        # Click handlers can open a menu or dialog.
        # Recheck the pointer after they return.
        from PySide6.QtGui import QCursor
        self.pointer_inside = (
            self.isVisible()
            and self.underMouse()
            and self.rect().contains(
                self.mapFromGlobal(QCursor.pos())
            )
        )
        self.sync_motion()

    def focusInEvent(self, event):
        self.keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason
        )
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        self.keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def keyPressEvent(self, event):
        self.keyboard_focus = True
        super().keyPressEvent(event)
        self.update()

    def event(self, event):
        result = super().event(event)

        if hasattr(self, "scale"):
            if event.type() in (
                QEvent.Type.WindowDeactivate,
                QEvent.Type.UngrabMouse
            ):
                self.reset_interaction()

        return result

    def changeEvent(self, event):
        super().changeEvent(event)

        if (
            event.type() == QEvent.Type.EnabledChange
            and hasattr(self, "scale")
        ):
            if not self.isEnabled():
                self.reset_interaction()
            else:
                self.sync_motion()

    def hideEvent(self, event):
        self.reset_interaction()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)

        p.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )
        p.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        dark = getattr(self.tray, "dark", True)

        rect = QRectF(self.rect()).adjusted(
            1, 1, -1, -1
        )

        if self.property("searchActive"):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(
                "#48494d" if dark else "#d4dce8"
            ))
            p.drawRoundedRect(rect, 7, 7)

        alpha = int(38 * self.highlight.value)

        if alpha:
            color = QColor(
                255 if dark else 0,
                255 if dark else 0,
                255 if dark else 0,
                alpha
            )

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(rect, 7, 7)

        if self.hasFocus() and self.keyboard_focus:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(
                QColor("#9980f6" if dark else "#5842e1"),
                1.5
            ))
            p.drawRoundedRect(rect, 7, 7)

        size = self.iconSize()

        center = QRectF(self.rect()).center()

        p.save()
        p.translate(center)
        p.scale(self.scale.value, self.scale.value)

        target = QRectF(
            -size.width() / 2,
            -size.height() / 2,
            size.width(),
            size.height()
        )

        self.icon().paint(
            p,
            target.toAlignedRect(),
            Qt.AlignmentFlag.AlignCenter,
            QIcon.Mode.Normal
            if self.isEnabled()
            else QIcon.Mode.Disabled
        )

        p.restore()
        p.end()
