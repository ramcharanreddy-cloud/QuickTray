from ui.dialogs import Dialogs
import sys, subprocess, winreg
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu, QMessageBox
from core.security import default_folders

class SettingsMixin:
    def save(self):
        self.settings.setValue('geometry_v9',self.expanded_geometry if self.collapsed else self.saveGeometry()); self.settings.setValue('layout_style',self.layout_style); self.settings.setValue('always_on_top',bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)); self.settings.setValue('favourites',self.favourites); self.settings.setValue('auto_hide',self.auto_hide); self.settings.sync()



    def options(self):
        from PySide6.QtCore import (
            Qt, QRectF, QVariantAnimation, QEasingCurve, QSize
        )
        from PySide6.QtGui import (
            QColor, QPainter, QPen, QPalette, QPixmap, QIcon
        )
        from PySide6.QtWidgets import (
            QApplication, QDialog, QWidget, QFrame, QLabel,
            QPushButton, QAbstractButton, QVBoxLayout,
            QHBoxLayout, QGridLayout, QStackedWidget,
            QScrollArea, QMessageBox, QButtonGroup,
            QToolButton
        )
        from ui.icons import logo, toolbar_icon

        tray = self
        def settings_accent():
            dark = (
                tray.theme == "dark" or
                (
                    tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            return "#9980f6" if dark else "#5842e1"

        pending = {
            "top": bool(
                tray.windowFlags() &
                Qt.WindowType.WindowStaysOnTopHint
            ),
            "layout": tray.layout_style,
            "reset": False,
            "exit": False
        }

        keypath = (
            r"Software\Microsoft\Windows\CurrentVersion\Run"
        )

        def startup_enabled():
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    winreg.QueryValueEx(key, "QuickTray")
                    return True
            except OSError:
                return False

        from ui.motion import (
            MotionChannel, reduced_motion_enabled
        )
        from ui.design import Timing, Easing

        class SettingsDialog(QDialog):
            def __init__(self, parent):
                super().__init__(parent)

                self._opening_started = False
                self._closing = False
                self._finishing = False
                self._result_code = 0
                self._rest_position = None

                self._window_motion = MotionChannel(
                    self, 1.0
                )

                self._window_motion.changed.connect(
                    self._apply_motion
                )

                self._window_motion.settled.connect(
                    self._motion_finished
                )

            def prepare_entrance(self):
                self._rest_position = self.pos()

                if reduced_motion_enabled():
                    self._opening_started = True
                    self.setWindowOpacity(1.0)
                    return

                self._window_motion.jump(0.0)
                self.setWindowOpacity(0.0)

            def showEvent(self, event):
                super().showEvent(event)

                if self._opening_started:
                    return

                self._opening_started = True

                self._window_motion.set_reduced_motion(
                    reduced_motion_enabled()
                )

                self._window_motion.animate(
                    1.0,
                    Timing.ARRIVAL,
                    Easing.ENTRANCE
                )

            def _apply_motion(self, value):
                value = max(0.0, min(1.0, value))

                self.setWindowOpacity(value)

                if (
                    not self._closing
                    and self._rest_position is not None
                ):
                    offset = round(8 * (1.0 - value))

                    self.move(
                        self._rest_position.x(),
                        self._rest_position.y() + offset
                    )

            def _motion_finished(self):
                if self._closing:
                    self._finish_dialog()
                else:
                    self.setWindowOpacity(1.0)

            def _finish_dialog(self):
                if self._finishing:
                    return

                self._finishing = True

                super().done(self._result_code)

            def done(self, result):
                if self._closing or self._finishing:
                    return

                self._result_code = int(result)

                self._window_motion.stop()
                self._closing = True
                self.setEnabled(False)

                if (
                    not self.isVisible()
                    or reduced_motion_enabled()
                ):
                    self._finish_dialog()
                    return

                self._window_motion.set_reduced_motion(
                    False
                )

                self._window_motion.animate(
                    0.0,
                    Timing.EXIT,
                    Easing.EXIT
                )

            def closeEvent(self, event):
                if self._finishing:
                    event.accept()
                    return

                event.ignore()

                if not self._closing:
                    self.reject()

        dialog = SettingsDialog(tray)
        dialog.setObjectName("settingsWindow")
        dialog.setWindowTitle("QuickTray Settings")
        dialog.setWindowIcon(logo())
        dialog.setMinimumSize(620, 400)

        colors = {}

        class Switch(QAbstractButton):
            def __init__(self, checked=False):
                super().__init__()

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
                        tray.theme == "dark" or
                        (
                            tray.theme == "system" and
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

        def make_icon(name, color):
            from ui.icons import toolbar_icon

            if name in (
                "general", "appearance", "position",
                "maintenance", "about", "licence", "hide"
            ):
                return toolbar_icon(name, color)

            pix = QPixmap(48, 48)
            pix.fill(Qt.GlobalColor.transparent)

            p = QPainter(pix)
            p.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            p.scale(2, 2)

            pen = QPen(QColor(color), 1.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)

            def line(x, y, a, b):
                p.drawLine(x, y, a, b)

            if name == "general":
                line(3, 7, 21, 7)
                line(3, 17, 21, 17)
                line(8, 4, 8, 10)
                line(16, 14, 16, 20)

            elif name == "appearance":
                p.drawEllipse(QRectF(7, 7, 10, 10))
                line(12, 2, 12, 5)
                line(12, 19, 12, 22)
                line(2, 12, 5, 12)
                line(19, 12, 22, 12)
                line(5, 5, 7, 7)
                line(17, 17, 19, 19)
                line(5, 19, 7, 17)
                line(17, 7, 19, 5)

            elif name == "position":
                line(12, 3, 12, 21)
                line(3, 12, 21, 12)
                for x, y, a, b in (
                    (9,6,12,3), (12,3,15,6),
                    (9,18,12,21), (12,21,15,18),
                    (6,9,3,12), (3,12,6,15),
                    (18,9,21,12), (21,12,18,15)
                ):
                    line(x,y,a,b)

            elif name == "maintenance":
                p.drawRoundedRect(
                    QRectF(5, 8, 14, 12), 2, 2
                )
                line(3, 8, 21, 8)
                line(9, 5, 15, 5)
                line(10, 11, 10, 17)
                line(14, 11, 14, 17)

            elif name == "about":
                p.drawEllipse(QRectF(3, 3, 18, 18))
                line(12, 11, 12, 17)
                line(12, 7, 12, 8)

            elif name == "github":
                from PySide6.QtGui import QPainterPath

                outline = QPainterPath()
                outline.moveTo(8, 20)
                outline.cubicTo(2, 18, 2, 10, 6, 7)
                outline.lineTo(6, 3)
                outline.lineTo(10, 6)
                outline.cubicTo(11, 5, 13, 5, 14, 6)
                outline.lineTo(18, 3)
                outline.lineTo(18, 7)
                outline.cubicTo(22, 10, 22, 18, 16, 20)
                p.drawPath(outline)

                line(9, 20, 9, 17)
                line(15, 20, 15, 17)
                line(9, 17, 15, 17)
                p.drawEllipse(QRectF(8, 10, 2, 2))
                p.drawEllipse(QRectF(14, 10, 2, 2))

            elif name == "licence":
                p.drawRoundedRect(
                    QRectF(5, 3, 14, 18), 2, 2
                )
                line(8, 7, 16, 7)
                line(8, 11, 16, 11)
                line(8, 15, 13, 15)

            elif name == "power":
                p.drawArc(
                    QRectF(4, 4, 16, 16), 130*16, 280*16
                )
                line(12, 2, 12, 11)

            elif name == "hide":
                p.drawEllipse(QRectF(3, 7, 18, 10))
                p.drawEllipse(QRectF(9, 9, 6, 6))
                line(3, 3, 21, 21)

            else:
                p.end()
                return toolbar_icon(
                    {
                        "updates": "refresh",
                        "folder": "folders"
                    }.get(name, name),
                    color
                )

            p.end()
            return QIcon(pix)

        from ui.design import Geometry, Spacing, Typography

        root = QHBoxLayout(dialog)
        root.setContentsMargins(16, 16, 18, 16)
        root.setSpacing(20)

        sidebar = QWidget()
        sidebar.setFixedWidth(
            Geometry.SETTINGS_SIDEBAR
        )
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(
            Spacing.CONTENT,
            Spacing.CONTENT,
            Spacing.CONTENT,
            Spacing.CONTENT
        )
        side.setSpacing(Spacing.CONTROL)

        heading = QLabel("Settings")
        heading.setObjectName("sideTitle")
        side.addWidget(heading)
        side.addSpacing(8)

        root.addWidget(sidebar)

        from PySide6.QtWidgets import QGraphicsOpacityEffect
        from PySide6.QtCore import QEvent

        class AnimatedSettingsStack(QStackedWidget):
            def __init__(self):
                super().__init__()

                self._phase = "idle"
                self._requested_index = 0

                self._effect = QGraphicsOpacityEffect(self)
                self._effect.setOpacity(1.0)
                self.setGraphicsEffect(self._effect)
                self._effect.setEnabled(False)

                self._motion = MotionChannel(self, 1.0)

                self._motion.changed.connect(
                    self._apply_transition
                )

                self._motion.settled.connect(
                    self._transition_finished
                )

            def _apply_transition(self, value):
                self._effect.setOpacity(
                    max(0.0, min(1.0, value))
                )

            def _reset_transition(self):
                self._motion.stop()
                self._phase = "idle"
                self._effect.setOpacity(1.0)
                self._effect.setEnabled(False)
                self._motion.jump(1.0)

            def navigate(self, index):
                if not 0 <= index < self.count():
                    return

                if dialog._closing:
                    return

                self._requested_index = index

                if (
                    reduced_motion_enabled()
                    or not self.isVisible()
                ):
                    self._reset_transition()
                    self.setCurrentIndex(index)
                    return

                if self._phase == "outgoing":
                    # Latest requested category wins.
                    return

                if index == self.currentIndex():
                    return

                self._motion.stop()
                self._phase = "outgoing"
                self._effect.setEnabled(True)

                self._motion.set_reduced_motion(False)

                self._motion.animate(
                    0.0,
                    Timing.PRESS,
                    Easing.EXIT
                )

            def _transition_finished(self):
                if self._phase == "outgoing":
                    self._phase = "incoming"

                    self.setCurrentIndex(
                        self._requested_index
                    )

                    self._motion.animate(
                        1.0,
                        Timing.LIFT,
                        Easing.ENTRANCE
                    )

                elif self._phase == "incoming":
                    self._phase = "idle"
                    self._effect.setOpacity(1.0)
                    self._effect.setEnabled(False)

            def hideEvent(self, event):
                self._reset_transition()
                super().hideEvent(event)

            def resizeEvent(self, event):
                super().resizeEvent(event)

                if (
                    hasattr(self, "_phase")
                    and self._phase != "idle"
                ):
                    target = self._requested_index
                    self._reset_transition()
                    self.setCurrentIndex(target)

        stack = AnimatedSettingsStack()
        root.addWidget(stack, 1)

        nav_buttons = []
        icon_labels = []
        theme_buttons = {}
        layout_buttons = {}

        navigation = QButtonGroup(dialog)
        navigation.setExclusive(True)

        class SettingsButton(QPushButton):
            def __init__(self, text, primary=False):
                super().__init__(text)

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
                        tray.theme == "dark" or
                        (
                            tray.theme == "system" and
                            QApplication.palette().color(
                                QPalette.ColorRole.Window
                            ).lightness() < 128
                        )
                    )

                    c = palette(dark)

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

        def button(
            text, callback, primary=False,
            destructive=False
        ):
            b = SettingsButton(text, primary)
            b.setProperty("destructive", destructive)
            b.clicked.connect(callback)
            return b

        from ui.motion import MotionChannel, reduced_motion_enabled
        from ui.design import Timing, palette

        selection_motion = MotionChannel(sidebar, 0.0)

        def repaint_navigation(*_):
            for control, _ in nav_buttons:
                control.update()

        selection_motion.changed.connect(repaint_navigation)

        def move_selection(index):
            selection_motion.set_reduced_motion(
                reduced_motion_enabled()
            )
            selection_motion.animate(
                float(index), Timing.STANDARD
            )

        class NavigationButton(QPushButton):
            def __init__(self, title):
                super().__init__(title)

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
                        tray.theme == "dark" or
                        (
                            tray.theme == "system" and
                            QApplication.palette().color(
                                QPalette.ColorRole.Window
                            ).lightness() < 128
                        )
                    )

                    c = palette(dark)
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
                    index = navigation.id(self)
                    pitch = self.height() + side.spacing()

                    offset = (
                        selection_motion.value - index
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

        def page(title, name):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            )
            scroll.setFrameShape(QFrame.Shape.NoFrame)

            content = QWidget()
            content.setObjectName("settingsPage")
            layout = QVBoxLayout(content)
            layout.setContentsMargins(16, 16, 16, 16)
            layout.setSpacing(8)

            label = QLabel(title)
            label.setObjectName("pageTitle")
            layout.addWidget(label)
            layout.addSpacing(12)

            scroll.setWidget(content)
            index = stack.addWidget(scroll)

            nav = NavigationButton(title)
            nav.setObjectName("sideNav")
            nav.setCheckable(True)
            nav.setFixedHeight(34)
            nav.setIconSize(
                QSize(Geometry.ICON_SIZE, Geometry.ICON_SIZE)
            )
            nav.setAccessibleName(title)
            nav.setToolTip(title)
            nav.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            navigation.addButton(nav, index)
            nav.clicked.connect(
                lambda checked=False, i=index:
                    stack.navigate(i)
            )
            nav_buttons.append((nav, name))
            side.addWidget(nav)

            return layout

        from PySide6.QtWidgets import QBoxLayout, QSizePolicy

        row_groups = {}

        class SettingsRow(QWidget):
            def __init__(self, icon, title, description, control):
                super().__init__()

                self.setObjectName("settingsRow")
                self.setMinimumHeight(
                    Geometry.SETTINGS_ROW_HEIGHT
                )

                outer = QHBoxLayout(self)
                outer.setContentsMargins(12, 12, 12, 12)
                outer.setSpacing(12)

                image = QLabel()
                image.setObjectName("tileIcon")
                image.setFixedSize(20, 20)
                image.setAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                icon_labels.append((image, icon))

                outer.addWidget(
                    image, 0,
                    Qt.AlignmentFlag.AlignTop
                )

                self.body = QBoxLayout(
                    QBoxLayout.Direction.LeftToRight
                )
                self.body.setSpacing(12)

                text = QWidget()
                text.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Preferred
                )

                labels = QVBoxLayout(text)
                labels.setContentsMargins(0, 0, 0, 0)
                labels.setSpacing(4)

                title_label = QLabel(title)
                title_label.setObjectName("settingTitle")
                title_label.setWordWrap(True)
                labels.addWidget(title_label)

                if description:
                    desc = QLabel(description)
                    desc.setObjectName(
                        "settingDescription"
                    )
                    desc.setWordWrap(True)
                    labels.addWidget(desc)

                self.control = control
                self.body.addWidget(text, 1)
                self.body.addWidget(
                    control, 0,
                    Qt.AlignmentFlag.AlignRight |
                    Qt.AlignmentFlag.AlignVCenter
                )

                outer.addLayout(self.body, 1)

            def resizeEvent(self, event):
                super().resizeEvent(event)

                required = max(
                    300,
                    self.control.sizeHint().width() + 220
                )

                direction = (
                    QBoxLayout.Direction.TopToBottom
                    if self.width() < required
                    else QBoxLayout.Direction.LeftToRight
                )

                if self.body.direction() != direction:
                    self.body.setDirection(direction)

        def tile(layout, icon, title, description, control):
            group = row_groups.get(layout)

            if group is None:
                frame = QFrame()
                frame.setObjectName("settingsGroup")

                group = QVBoxLayout(frame)
                group.setContentsMargins(0, 0, 0, 0)
                group.setSpacing(0)

                if layout.count() > 2:
                    layout.addSpacing(12)

                layout.addWidget(frame)
                row_groups[layout] = group

            else:
                separator = QFrame()
                separator.setObjectName(
                    "settingsSeparator"
                )
                separator.setFixedHeight(1)

                separator_layout = QHBoxLayout()
                separator_layout.setContentsMargins(
                    12, 0, 12, 0
                )
                separator_layout.addWidget(separator)
                group.addLayout(separator_layout)

            row = SettingsRow(
                icon, title, description, control
            )

            group.addWidget(row)
            return row

        def toggle(layout, icon, title, description,
                   checked, callback):
            control = Switch(checked)
            control.setAccessibleName(title)
            control.toggled.connect(callback)
            tile(
                layout, icon, title, description, control
            )
            return control

        def confirm(title, text):
            box = QMessageBox(dialog)
            box.setWindowTitle(title)
            box.setTextFormat(Qt.TextFormat.PlainText)
            box.setText(text)
            box.setIcon(QMessageBox.Icon.Question)
            box.setStandardButtons(
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )
            box.setDefaultButton(
                QMessageBox.StandardButton.No
            )
            return (
                box.exec() ==
                QMessageBox.StandardButton.Yes
            )

        def change_startup(enabled):
            try:
                with winreg.CreateKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    if enabled:
                        if getattr(sys, "frozen", False):
                            command = subprocess.list2cmdline(
                                [sys.executable, "--hidden"]
                            )
                        else:
                            exe = Path(
                                sys.executable
                            ).with_name("pythonw.exe")
                            script = (
                                Path(__file__).resolve()
                                .parent.parent / "quicktray.py"
                            )
                            command = subprocess.list2cmdline(
                                [str(exe), str(script), "--hidden"]
                            )
                        winreg.SetValueEx(
                            key, "QuickTray", 0,
                            winreg.REG_SZ, command
                        )
                    else:
                        try:
                            winreg.DeleteValue(key, "QuickTray")
                        except FileNotFoundError:
                            pass
            except OSError as exc:
                previous = startup_switch.blockSignals(True)
                startup_switch.setChecked(startup_enabled())
                startup_switch.position = float(
                    startup_switch.isChecked()
                )
                startup_switch.blockSignals(previous)
                startup_switch.update()
                QMessageBox.warning(
                    dialog, "QuickTray", str(exc)
                )

        def change_auto_hide(enabled):
            tray.auto_hide = enabled
            tray.save()

        # GENERAL

        general = page("General", "general")

        toggle(
            general, "pin", "Always on top",
            "Keep the tray above other windows",
            pending["top"],
            lambda value: pending.update(top=value)
        )

        startup_switch = toggle(
            general, "power", "Start with Windows",
            "Launch automatically when you sign in",
            startup_enabled(), change_startup
        )

        toggle(
            general, "hide", "Hide after drop",
            "Hide after a successful file transfer",
            tray.auto_hide, change_auto_hide
        )

        general.addStretch()

        # APPEARANCE

        appearance = page("Appearance", "appearance")

        def section(layout, title):
            label = QLabel(title)
            label.setObjectName("sectionTitle")
            layout.addWidget(label)

        def draw_theme_preview(p, rect, kind):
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
            def __init__(self, text, kind):
                super().__init__()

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
                        tray.theme == "dark" or
                        (
                            tray.theme == "system" and
                            QApplication.palette().color(
                                QPalette.ColorRole.Window
                            ).lightness() < 128
                        )
                    )

                    c = palette(dark)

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
                        p, preview_rect, self.kind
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

        def choice(text, kind, callback):
            b = ThemeCard(text, kind)
            b.clicked.connect(callback)
            return b

        def select_theme(value):
            tray.theme = value
            tray.settings.setValue("appearance", value)
            tray.settings.sync()
            tray.apply_theme()
            for key, control in theme_buttons.items():
                control.setChecked(key == value)
            apply_settings_theme()

        section(appearance, "Colour theme")

        themes = QGridLayout()
        themes.setSpacing(8)
        theme_group = QButtonGroup(dialog)

        for key, label in (
            ("system", "System"),
            ("light", "Light"),
            ("dark", "Dark")
        ):
            b = choice(
                label, key,
                lambda checked=False, k=key:
                    select_theme(k)
            )
            theme_group.addButton(b)
            b.setChecked(tray.theme == key)
            theme_buttons[key] = b
            column = ("system", "light", "dark").index(key)
            themes.addWidget(b, 0, column)

        for column in range(3):
            themes.setColumnStretch(column, 1)
            themes.setColumnMinimumWidth(column, 104)

        appearance.addLayout(themes)
        appearance.addSpacing(12)

        from PySide6.QtWidgets import (
            QSlider, QStyle, QStyleOptionSlider
        )

        class OpacitySlider(QSlider):
            def __init__(self):
                super().__init__(
                    Qt.Orientation.Horizontal
                )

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

                    dark = tray.dark
                    c = palette(dark)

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

        opacity_control = QWidget()

        opacity_layout = QHBoxLayout(opacity_control)

        opacity_layout.setContentsMargins(0, 0, 0, 0)
        opacity_layout.setSpacing(8)

        opacity_slider = OpacitySlider()

        opacity_slider.setValue(
            max(50, min(100, tray.settings.value(
                "tray_opacity", 90, type=int
            )))
        )

        opacity_value = QLabel(
            f"{opacity_slider.value()}%"
        )

        opacity_value.setObjectName("opacityValue")
        opacity_value.setFixedWidth(36)

        opacity_value.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        opacity_layout.addWidget(opacity_slider, 1)
        opacity_layout.addWidget(opacity_value)

        def change_opacity(value):
            opacity_value.setText(f"{value}%")
            tray.set_tray_opacity(value)

        opacity_slider.valueChanged.connect(
            change_opacity
        )

        opacity_slider.sliderReleased.connect(
            tray.settings.sync
        )

        section(appearance, "Material")

        tile(
            appearance,
            "appearance",
            "Tray opacity",
            "Adjust the transparency of the tray background.",
            opacity_control
        )

        appearance.addStretch()

        # POSITION

        position = page("Position", "position")

        docking = Switch(False)
        docking.setEnabled(False)

        tile(
            position, "position", "Snap to screen edges",
            "Coming with adaptive docking",
            docking
        )

        def reset_position():
            if confirm(
                "Reset tray position",
                "Move QuickTray to the top-centre of its screen?"
            ):
                pending["reset"] = True
                dialog.accept()

        tile(
            position, "position", "Tray position",
            "Move the tray to the top of the screen",
            button("Reset", reset_position)
        )
        position.addStretch()

        # MAINTENANCE

        maintenance = page("Maintenance", "maintenance")

        def clear_favourites():
            if confirm(
                "Clear favourites",
                "Remove all saved favourites? "
                "Your actual files will not be deleted."
            ):
                tray.favourites = []
                tray.save()
                tray.scan_signature = None
                tray.change_timer.start()

        def clear_folders():
            if confirm(
                "Remove custom folders",
                "Stop watching all custom folders? "
                "Your actual files will not be deleted."
            ):
                tray.custom_folders = []
                tray.apply_watched_folders()
                tray.save()

        tile(
            maintenance, "maintenance", "Clear favourites",
            "Remove saved favourites",
            button("Clear", clear_favourites, destructive=True)
        )

        tile(
            maintenance, "folder", "Custom watched folders",
            "Keep your actual files untouched",
            button("Remove", clear_folders, destructive=True)
        )

        tile(
            maintenance, "maintenance", "Clipboard history",
            "Remove all saved clipboard entries",
            button(
                "Clear history",
                lambda: tray.clear_clipboard_history(dialog),
                destructive=True
            )
        )

        def request_exit():
            if confirm(
                "Exit QuickTray",
                "Close QuickTray completely?"
            ):
                pending["exit"] = True
                dialog.accept()

        tile(
            maintenance, "power", "Exit QuickTray",
            "Close the application",
            button("Exit", request_exit, destructive=True)
        )
        maintenance.addStretch()

        # UPDATES

        updates = page("Updates", "updates")

        update_card = QFrame()
        update_card.setObjectName("settingTile")
        update_layout = QVBoxLayout(update_card)
        update_layout.setContentsMargins(16, 16, 16, 16)
        update_layout.setSpacing(12)

        update_icon = QLabel()
        update_icon.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_icon.setPixmap(
            make_icon("updates", settings_accent()).pixmap(36, 36)
        )
        update_layout.addWidget(update_icon)

        update_title = QLabel("QuickTray")
        update_title.setObjectName("heroTitle")
        update_title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_title)

        update_status = QLabel("Update service coming soon")
        update_status.setObjectName("settingDescription")
        update_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_status)

        check = button(
            "Check for updates", lambda: None, True
        )
        check.setEnabled(False)
        update_layout.addWidget(
            check, 0, Qt.AlignmentFlag.AlignHCenter
        )

        updates.addWidget(update_card)

        automatic = Switch(False)
        automatic.setEnabled(False)

        tile(
            updates, "updates", "Automatic update checks",
            "Available after installer integration",
            automatic
        )

        release_notes = button("View", lambda: None)
        release_notes.setEnabled(False)

        tile(
            updates, "about", "Release notes",
            "Stable release channel planned",
            release_notes
        )
        updates.addStretch()

        # ABOUT

        about = page("About", "about")

        about_card = QFrame()
        about_card.setObjectName("settingTile")
        about_layout = QVBoxLayout(about_card)
        about_layout.setContentsMargins(16, 14, 16, 14)
        about_layout.setSpacing(6)

        app_logo = QLabel()
        app_logo.setPixmap(logo().pixmap(52, 52))
        app_logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_logo)

        app_name = QLabel("QuickTray")
        app_name.setObjectName("heroTitle")
        app_name.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_name)

        app_version = QLabel("Development build")
        app_version.setObjectName("settingDescription")
        app_version.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_version)

        about.addWidget(about_card)

        for title, description in (
            ("GitHub repository", "Link pending verification"),
            ("Licence", "Release information pending")
        ):
            control = button("View", lambda: None)
            control.setEnabled(False)
            tile(
                about,
                "github" if title == "GitHub repository"
                else "licence",
                title, description, control
            )

        about.addStretch()

        side.addStretch()

        # THEME

        def apply_settings_theme():
            update_icon.setPixmap(
                make_icon(
                    "updates", settings_accent()
                ).pixmap(36, 36)
            )

            dark = (
                tray.theme == "dark" or
                (
                    tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            tokens = palette(dark)

            colors.update(
                bg=tokens.surface,
                tile=tokens.card,
                fg=tokens.foreground,
                muted=tokens.muted,
                hover=tokens.hover,
                border=tokens.border,
                off="#383a3e" if dark else "#d1d5db",
                icon="#343943" if dark else "#e7edf6",
                active="#253b53" if dark else "#dbeafe"
            )

            c = colors

            dialog.setStyleSheet(f"""
                QDialog, QWidget#settingsPage,
                QScrollArea, QStackedWidget {{
                    background:{c["bg"]};
                    color:{c["fg"]};
                    border:0;
                }}

                QLabel {{
                    background:transparent;
                    color:{c["fg"]};
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    border:0;
                }}

                QScrollBar:vertical {{
                    background:transparent;
                    width:4px;
                    margin:0;
                    border:0;
                }}

                QScrollBar::handle:vertical {{
                    background:{c["border"]};
                    min-height:24px;
                    border-radius:2px;
                }}

                QScrollBar::handle:vertical:hover {{
                    background:{c["muted"]};
                }}

                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {{
                    height:0;
                    background:transparent;
                    border:0;
                }}

                QScrollBar::add-page:vertical,
                QScrollBar::sub-page:vertical {{
                    background:transparent;
                }}

                QLabel#sideTitle {{
                    font-size:18px;
                    font-weight:600;
                    padding-left:4px;
                }}

                QLabel#pageTitle {{
                    font-size:18px;
                    font-weight:600;
                }}

                QLabel#heroTitle {{
                    font-size:18px;
                    font-weight:600;
                }}

                QLabel#sectionTitle {{
                    font-size:11px;
                    font-weight:600;
                    padding:0;
                }}

                QLabel#settingTitle {{
                    font-size:12px;
                    font-weight:500;
                }}

                QLabel#settingDescription {{
                    color:{c["muted"]};
                    font-size:11px;
                    font-weight:400;
                }}

                QFrame#settingTile,
                QFrame#settingsGroup {{
                    background:{c["tile"]};
                    border:0;
                    border-radius:8px;
                }}

                QWidget#settingsRow {{
                    background:transparent;
                    border:0;
                }}

                QFrame#settingsSeparator {{
                    background:{"rgba(255,255,255,31)" if dark else "rgba(0,0,0,31)"};
                    border:0;
                }}

                QLabel#tileIcon {{
                    background:transparent;
                    border:0;
                }}

                QPushButton {{
                    color:{c["fg"]};
                    font-family:"Segoe UI";
                    font-size:12px;
                    border:0;
                }}

                QPushButton#sideNav {{
                    background:transparent;
                    color:{c["muted"]};
                    border:1px solid transparent;
                    border-radius:7px;
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    font-weight:400;
                    text-align:left;
                    padding:0 6px;
                }}

                QPushButton#sideNav:hover {{
                    background:{c["hover"]};
                    color:{c["fg"]};
                }}

                QPushButton#sideNav:checked {{
                    background:{"#48494d" if dark else "#d4dce8"};
                    color:{c["fg"]};
                    font-weight:600;
                }}

                QPushButton#capsuleButton,
                QPushButton#primaryButton {{
                    background:transparent;
                    border:1px solid transparent;
                    border-radius:7px;
                    padding:0 12px;
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    font-weight:500;
                }}

                QSlider#opacitySlider {{
                    background:transparent;
                    border:0;
                    padding:0;
                }}

                QSlider#opacitySlider::groove:horizontal {{
                    background:transparent;
                    height:9px;
                    border:0;
                }}

                QSlider#opacitySlider::handle:horizontal {{
                    background:transparent;
                    border:0;
                    width:24px;
                    margin:-8px 0;
                }}

                QLabel#opacityValue {{
                    font-size:12px;
                    font-weight:500;
                }}

                QToolButton#visualChoice {{
                    background:transparent;
                    border:0;
                    padding:0;
                }}

                QPushButton:focus {{
                    border:1px solid {settings_accent()};
                }}

                QPushButton#sideNav:focus {{
                    border:1px solid transparent;
                }}

                QPushButton#sideNav[keyboardFocus="true"] {{
                    border:2px solid {settings_accent()};
                }}

                QPushButton:disabled,
                QPushButton#primaryButton:disabled,
                QPushButton#capsuleButton:disabled {{
                    color:{"#777a84" if dark else "#92959e"};
                    background:{"#303136" if dark else "#e7e8ec"};
                    border:1px solid {c["hover"]};
                }}

                QMessageBox {{
                    background:{c["bg"]};
                    color:{c["fg"]};
                }}

                QMessageBox QPushButton {{
                    background:{c["hover"]};
                    border-radius:8px;
                    padding:8px 16px;
                    min-width:60px;
                }}

                QScrollBar:vertical {{
                    background:transparent;
                    width:3px;
                }}

                QScrollBar::handle:vertical {{
                    background:#777980;
                    border-radius:2px;
                    min-height:24px;
                }}

                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {{
                    height:0;
                }}

                QScrollBar::add-page:vertical,
                QScrollBar::sub-page:vertical {{
                    background:transparent;
                }}
            """)

            for control, name in nav_buttons:
                control.setIcon(
                    make_icon(
                        name,
                        settings_accent() if control.isChecked()
                        else c["muted"]
                    )
                )

            for label, name in icon_labels:
                label.setPixmap(
                    make_icon(name, c["muted"]).pixmap(16, 16)
                )

            for control in dialog.findChildren(Switch):
                control.update()

        def refresh_nav_icons(index):
            for control, name in nav_buttons:
                control.setIcon(
                    make_icon(
                        name,
                        settings_accent() if navigation.id(control) == index
                        else colors["muted"]
                    )
                )

        navigation.button(0).setChecked(True)
        apply_settings_theme()
        stack.currentChanged.connect(refresh_nav_icons)
        stack.currentChanged.connect(move_selection)

        selection_motion.jump(
            float(stack.currentIndex())
        )

        for control, _ in nav_buttons:
            control.label_motion.jump(
                float(control.isChecked())
            )
        stack.setCurrentIndex(0)

        Dialogs.prepare(dialog, tray)
        dialog.resize(680, 420)

        screen = tray.screen() or QApplication.primaryScreen()
        if screen is not None:
            geometry = dialog.frameGeometry()
            geometry.moveCenter(
                screen.availableGeometry().center()
            )
            dialog.move(geometry.topLeft())

        # Do not use Dialogs.execute here:
        # it restores the parent's old window flags.

        dialog.prepare_entrance()
        dialog.exec()

        current_top = bool(
            tray.windowFlags() &
            Qt.WindowType.WindowStaysOnTopHint
        )

        if pending["top"] != current_top:
            tray.pin()

        if pending["layout"] != tray.layout_style:
            tray.layout_style = pending["layout"]
            tray.build_layout()

        if pending["reset"]:
            if tray.collapsed:
                tray.build_layout()

            screen = (
                tray.screen() or QApplication.primaryScreen()
            )
            if screen is not None:
                area = screen.availableGeometry()
                geometry = tray.frameGeometry()

                x = area.x() + max(
                    0, (area.width() - geometry.width()) // 2
                )
                y = area.y() + 8

                tray.move(x, y)

        tray.save()

        if pending["exit"]:
            tray.exit_app()
