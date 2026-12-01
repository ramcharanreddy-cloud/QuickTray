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

        if not self.isEnabled():
            self.highlight.animate(0.0, 120)
            self.scale.animate(1.0, 140)

        elif self.isDown():
            self.highlight.animate(1.0, 90)
            self.scale.animate(
                0.94 if self.logo else 0.91,
                90
            )

        elif self.underMouse():
            self.highlight.animate(0.65, 120)
            self.scale.animate(
                1.06 if self.logo else 1.0,
                180 if self.logo else 140
            )

        else:
            self.highlight.animate(0.0, 120)
            self.scale.animate(1.0, 140)

    def enterEvent(self, event):
        super().enterEvent(event)
        self.sync_motion()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.sync_motion()

    def changeEvent(self, event):
        super().changeEvent(event)

        if (
            event.type() == QEvent.Type.EnabledChange
            and hasattr(self, "scale")
        ):
            self.sync_motion()

    def hideEvent(self, event):
        self.highlight.jump(0.0)
        self.scale.jump(1.0)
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

        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(
                QColor("#9980f6"), 1.5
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
