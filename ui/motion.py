"""Shared event-driven motion controller for QuickTray."""

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QObject,
    QPointF,
    QVariantAnimation,
    Signal,
)

from ui.design import Easing, Timing


def easing_curve(points=Easing.STANDARD):
    x1, y1, x2, y2 = points

    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(
        QPointF(x1, y1),
        QPointF(x2, y2),
        QPointF(1.0, 1.0),
    )
    return curve


class MotionChannel(QObject):
    changed = Signal(float)
    settled = Signal()

    def __init__(self, parent=None, initial=0.0):
        super().__init__(parent)

        self._value = float(initial)
        self._target = self._value
        self._reduced = False

        self._animation = QVariantAnimation(self)
        self._animation.valueChanged.connect(self._frame)
        self._animation.finished.connect(self._finish)

    @property
    def value(self):
        return self._value

    @property
    def target(self):
        return self._target

    @property
    def running(self):
        return (
            self._animation.state()
            == QAbstractAnimation.State.Running
        )

    def _frame(self, value):
        value = float(value)

        if value != self._value:
            self._value = value
            self.changed.emit(value)

    def _finish(self):
        self._frame(self._target)
        self.settled.emit()

    def set_reduced_motion(self, enabled):
        self._reduced = bool(enabled)

        if self._reduced and self.running:
            self.jump(self._target)

    def jump(self, value):
        self._animation.stop()
        self._target = float(value)
        self._frame(self._target)
        self.settled.emit()

    def stop(self):
        self._animation.stop()
        self._target = self._value

    def animate(
        self,
        target,
        duration=Timing.STANDARD,
        curve=Easing.STANDARD,
    ):
        target = float(target)

        if self.running and target == self._target:
            return

        if target == self._value:
            self.jump(target)
            return

        self._animation.stop()
        self._target = target

        if self._reduced or duration <= 0:
            self.jump(target)
            return

        self._animation.blockSignals(True)

        try:
            self._animation.setStartValue(self._value)
            self._animation.setEndValue(target)
            self._animation.setDuration(int(duration))
            self._animation.setEasingCurve(
                easing_curve(curve)
            )
            self._animation.setCurrentTime(0)
        finally:
            self._animation.blockSignals(False)

        self._animation.start()



from math import exp
from time import monotonic

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer


class DragMotion(QObject):
    def __init__(self, tray):
        super().__init__(tray)

        self.tray = tray
        self.position = QPointF(tray.pos())
        self.destination = QPointF(tray.pos())
        self.cursor = QPoint()
        self.reduced = False
        self.active = False
        self.last_frame = 0.0

        self.timer = QTimer(self)
        self.timer.setInterval(8)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)

        tray.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() in (
            QEvent.Type.Hide,
            QEvent.Type.Close,
            QEvent.Type.WindowDeactivate,
        ):
            self.cancel()

        return False

    def set_reduced_motion(self, enabled):
        self.reduced = bool(enabled)

        if self.reduced and self.active:
            self.timer.stop()
            self.position = QPointF(self.destination)
            self.apply()

    def track(self, target, cursor):
        if not self.active:
            self.position = QPointF(self.tray.pos())
            self.active = True

        self.destination = QPointF(target)
        self.cursor = QPoint(cursor)

        if self.reduced:
            self.position = QPointF(target)
            self.apply()
            return

        if not self.timer.isActive():
            self.last_frame = monotonic()
            self.timer.start()

    def apply(self):
        self.tray.constrain_position(
            self.position.toPoint(),
            self.cursor
        )

    def tick(self):
        if not self.active or not self.tray.isVisible():
            self.cancel()
            return

        now = monotonic()
        dt = max(0.0, now - self.last_frame)
        self.last_frame = now

        alpha = 1.0 - exp(-dt / 0.008)

        self.position += (
            self.destination - self.position
        ) * alpha

        delta = self.destination - self.position

        if abs(delta.x()) + abs(delta.y()) < 0.5:
            self.position = QPointF(self.destination)
            self.timer.stop()

        self.apply()

    def finish(self, target, cursor):
        self.timer.stop()
        self.active = False
        self.position = QPointF(target)
        self.destination = QPointF(target)
        self.cursor = QPoint(cursor)
        self.apply()

    def cancel(self):
        self.timer.stop()
        self.active = False


def drag_motion(tray):
    controller = getattr(tray, "_drag_motion", None)

    if controller is None:
        controller = DragMotion(tray)
        tray._drag_motion = controller

    return controller



def reduced_motion_enabled():
    import sys

    if sys.platform != "win32":
        return False

    try:
        import ctypes
        from ctypes import wintypes

        enabled = wintypes.BOOL()

        result = ctypes.windll.user32.SystemParametersInfoW(
            0x1042,
            0,
            ctypes.byref(enabled),
            0
        )

        return bool(result) and not bool(enabled.value)

    except (OSError, AttributeError):
        return False
