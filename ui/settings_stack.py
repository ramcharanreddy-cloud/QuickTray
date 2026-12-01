"""Animated settings category transitions."""

from PySide6.QtWidgets import (
    QStackedWidget, QGraphicsOpacityEffect
)
from ui.motion import MotionChannel, reduced_motion_enabled
from ui.design import Timing, Easing


class AnimatedSettingsStack(QStackedWidget):
    def __init__(self, dialog):
        super().__init__()
        self._dialog = dialog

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

        if self._dialog._closing:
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
