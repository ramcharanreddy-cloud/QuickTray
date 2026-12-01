"""Animated QuickTray settings dialog."""

from PySide6.QtWidgets import QDialog

from ui.design import Easing, Timing
from ui.motion import MotionChannel, reduced_motion_enabled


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
