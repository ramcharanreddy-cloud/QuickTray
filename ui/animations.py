from time import monotonic

from PySide6.QtCore import QTimer, Qt

from ui.design import Timing, Easing
from ui.motion import easing_curve


class Motion:
    def __init__(self, view):
        self.view = view
        self.hover = {}
        self.arrivals = {}
        self.target = None

        self._transitions = {}
        self._standard = easing_curve(Easing.STANDARD)
        self._entrance = easing_curve(Easing.ENTRANCE)
        self._reduced = False

        self.timer = QTimer(view)
        self.timer.setInterval(16)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)

    def _sample(self, path, now):
        transition = self._transitions.get(path)

        if transition is None:
            return self.hover.get(path, 0.0)

        start, goal, began, duration = transition
        progress = min(1.0, max(0.0, (now-began)/duration))

        if progress >= 1.0:
            return goal

        eased = self._standard.valueForProgress(progress)
        return start + (goal-start)*eased

    def point(self, path):
        if path == self.target:
            return

        now = monotonic()
        previous = self.target
        self.target = path

        for key in (previous, path):
            if key is None:
                continue

            current = self._sample(key, now)
            goal = float(key == path)

            if self._reduced or current == goal:
                self._transitions.pop(key, None)

                if goal:
                    self.hover[key] = goal
                else:
                    self.hover.pop(key, None)

                continue

            duration = (
                Timing.HOVER if goal else Timing.RELEASE
            ) / 1000.0

            self._transitions[key] = (
                current, goal, now, duration
            )

        self.view.viewport().update()

        if self._transitions or self.arrivals:
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()

    def arrive(self, path):
        if self._reduced:
            self.view.viewport().update()
            return

        self.arrivals[path] = monotonic()

        if not self.timer.isActive():
            self.timer.start()

    def tick(self):
        if not self.view.isVisible():
            self.hover.clear()
            self.arrivals.clear()
            self._transitions.clear()
            self.target = None
            self.timer.stop()
            return

        now = monotonic()

        for path, transition in list(self._transitions.items()):
            value = self._sample(path, now)

            if value:
                self.hover[path] = value
            else:
                self.hover.pop(path, None)

            if now-transition[2] >= transition[3]:
                self._transitions.pop(path, None)

        duration = Timing.ARRIVAL / 1000.0

        self.arrivals = {
            path: began
            for path, began in self.arrivals.items()
            if now-began < duration
        }

        self.view.viewport().update()

        if not self._transitions and not self.arrivals:
            self.timer.stop()

    def progress(self, path):
        if self._reduced or path not in self.arrivals:
            return 1.0

        duration = Timing.ARRIVAL / 1000.0

        progress = min(
            1.0,
            max(
                0.0,
                (monotonic()-self.arrivals[path])/duration
            )
        )

        return self._entrance.valueForProgress(progress)

    def set_reduced_motion(self, enabled):
        self._reduced = bool(enabled)

        if self._reduced:
            self.timer.stop()
            self._transitions.clear()
            self.arrivals.clear()
            self.hover.clear()

            if self.target is not None:
                self.hover[self.target] = 1.0

            self.view.viewport().update()
