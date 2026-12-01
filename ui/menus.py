from ui.dialogs import Dialogs
from PySide6.QtWidgets import QMenu, QMessageBox
from PySide6.QtGui import QImage, QPixmap, QIcon
from PySide6.QtCore import Qt
from pathlib import Path

def is_image(path):
    return Path(path).suffix.lower() in {".png",".jpg",".jpeg",".webp",".bmp",".gif"}

def show_bubbles(tray):
    menu=QMenu(tray)
    menu.setStyleSheet('QMenu {border-radius:14px; padding:8px;} QMenu::item {padding:9px 18px; border-radius:10px;}')
    settings=menu.addAction('Settings'); stack=menu.addAction('Show all files' if tray.stack_open else 'Expand image stack ('+str(sum(is_image(tray.files.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(tray.files.count())))+')'); hide=menu.addAction('Hide tray')

    history = tray.clipboard_history
    clipboard_menu = menu.addMenu(
        f"Clipboard history ({len(history.entries)})"
    )

    if not history.entries:
        clipboard_menu.addAction("No copied items").setEnabled(False)

    for entry in history.entries:
        if entry["kind"] == "text":
            preview = entry["data"].decode("utf-8")
            preview = " ".join(preview.split())
            label = preview[:45]
            if len(preview) > 45:
                label += "..."
            item = clipboard_menu.addAction(label.replace("&", "&&"))
        else:
            image = QImage.fromData(entry["data"], "PNG")
            item = clipboard_menu.addAction(
                f"Image ({image.width()} x {image.height()})"
            )
            thumbnail = image.scaled(
                48, 48, Qt.AspectRatioMode.KeepAspectRatio
            )
            item.setIcon(QIcon(QPixmap.fromImage(thumbnail)))

        item.triggered.connect(
            lambda checked=False, e=entry: history.restore(e)
        )

    menu.addSeparator()

    pause = menu.addAction(
        "Resume clipboard monitoring" if history.paused
        else "Pause clipboard monitoring"
    )
    pause.triggered.connect(history.toggle_pause)

    clear = menu.addAction("Clear clipboard history")

    def clear_history():
        if Dialogs.question(
            tray, "QuickTray", "Clear all clipboard history?"
        ) == Dialogs.StandardButton.Yes:
            history.clear()

    from PySide6.QtCore import QTimer
    clear.triggered.connect(
        lambda checked=False: QTimer.singleShot(0, clear_history)
    )

    action=menu.exec(tray.buttons['settings'].mapToGlobal(tray.buttons['settings'].rect().bottomLeft()))
    if action==settings: tray.options()
    elif action==hide: tray.hide_animated()
    elif action==stack: show_stack(tray)

def show_stack(tray):
    from ui.design import Timing, Easing
    from ui.motion import easing_curve, reduced_motion_enabled
    from PySide6.QtCore import (
        QRectF, QVariantAnimation, QEvent
    )
    from PySide6.QtGui import QPainter, QPixmap
    from PySide6.QtWidgets import QWidget, QStyleOptionViewItem

    view = tray.files

    if view.dragging or getattr(view, "_stack_animating", False):
        return

    role = Qt.ItemDataRole.UserRole
    viewport = view.viewport()

    def positions():
        result = {}
        bounds = viewport.rect()

        for row in range(view.count()):
            item = view.item(row)

            if item.isHidden():
                continue

            rect = view.visualItemRect(item)

            if not bounds.intersects(rect):
                continue

            if rect.width() <= 0 or rect.height() <= 0:
                continue

            dpr = viewport.devicePixelRatioF()
            pix = QPixmap(
                max(1, round(rect.width() * dpr)),
                max(1, round(rect.height() * dpr))
            )
            pix.setDevicePixelRatio(dpr)
            pix.fill(Qt.GlobalColor.transparent)

            option = QStyleOptionViewItem()
            option.initFrom(view)
            option.rect = rect.translated(-rect.topLeft())

            painter = QPainter(pix)
            try:
                view.itemDelegate().paint(
                    painter,
                    option,
                    view.indexFromItem(item)
                )
            finally:
                painter.end()

            result[item.data(role)] = (
                QRectF(rect),
                pix,
                item.text()
            )

        return result

    def stack_rect():
        for row in range(view.count()):
            item = view.item(row)

            if item.data(int(role) + 20):
                return QRectF(view.visualItemRect(item))

        return None

    before = positions()
    old_stack = stack_rect()

    view._stack_animating = True
    view.motion.point(None)
    view.clearSelection()

    tray.stack_open = not tray.stack_open
    tray.update_stack()
    view.doItemsLayout()
    view.scrollToTop()

    after = positions()
    new_stack = stack_rect()

    if hasattr(tray, "sync_stack_button"):
        tray.sync_stack_button()

    if reduced_motion_enabled() or not before or not after:
        view._stack_animating = False
        return

    expanding = tray.stack_open

    stagger_keys = [
        key for key in (after if expanding else before)
        if is_image(key)
        and (
            key not in before if expanding
            else key not in after
        )
    ]

    if not expanding:
        stagger_keys.reverse()

    delays = {
        key: min(
            index * Timing.IMAGE_STAGGER,
            Timing.IMAGE_STAGGER_CAP
        )
        for index, key in enumerate(stagger_keys)
    }

    max_delay = max(delays.values(), default=0)
    total_duration = Timing.STACK + max_delay

    curve = easing_curve(
        Easing.SPATIAL if expanding
        else Easing.CONTRACTION
    )

    class StackOverlay(QWidget):
        def __init__(self):
            super().__init__(viewport)
            self.progress = 0.0
            self.setGeometry(viewport.rect())
            self.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents
            )
            self.setAttribute(
                Qt.WidgetAttribute.WA_NoSystemBackground
            )

        def eventFilter(self, watched, event):
            kind = event.type()

            if kind in (
                QEvent.Type.Hide,
                QEvent.Type.Close,
            ):
                finish()

            elif kind == QEvent.Type.Resize:
                if watched is viewport:
                    self.setGeometry(viewport.rect())
                    self.update()
                else:
                    finish()

            return False

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform
            )

            elapsed = self.progress * total_duration

            for key in dict.fromkeys(
                list(before) + list(after)
            ):
                delay = delays.get(key, 0)

                local = max(
                    0.0, min(
                        1.0,
                        (elapsed - delay) / Timing.STACK
                    )
                )

                p = curve.valueForProgress(local)

                first = before.get(key)
                last = after.get(key)

                if first is None:
                    if old_stack is None:
                        continue
                    start = old_stack
                    end, pix, label = last
                    opacity = p

                elif last is None:
                    if new_stack is None:
                        continue
                    start, pix, label = first
                    end = new_stack
                    opacity = 1.0 - p

                else:
                    start = first[0]
                    end, pix, label = last
                    opacity = 1.0

                x = start.x() + (end.x()-start.x())*p
                y = start.y() + (end.y()-start.y())*p
                width = start.width() + (
                    end.width()-start.width()
                )*p

                height = start.height() + (
                    end.height()-start.height()
                )*p

                painter.setOpacity(opacity)
                painter.drawPixmap(
                    QRectF(x, y, width, height),
                    pix,
                    QRectF(pix.rect())
                )

            painter.end()

    overlay = StackOverlay()
    view._stack_overlay = overlay

    # Suppress normal item painting during the transition.
    view._stack_transition_paint = True
    overlay.show()
    overlay.raise_()
    viewport.update()

    animation = QVariantAnimation(view)
    view._stack_animation = animation
    animation.setDuration(total_duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    from PySide6.QtCore import QEasingCurve

    animation.setEasingCurve(
        QEasingCurve.Type.Linear
    )

    def frame(value):
        overlay.progress = float(value)
        overlay.update()

    finished = False
    watched_widgets = (tray, view, viewport)

    def finish():
        nonlocal finished

        if finished:
            return

        finished = True
        animation.stop()

        for widget in watched_widgets:
            widget.removeEventFilter(overlay)

        view._stack_transition_paint = False
        view._stack_animating = False
        view._stack_overlay = None
        view._stack_animation = None

        overlay.hide()
        overlay.deleteLater()
        animation.deleteLater()

        view.layout_timer.start(0)
        viewport.update()

    animation.valueChanged.connect(frame)
    animation.finished.connect(finish)

    for widget in watched_widgets:
        widget.installEventFilter(overlay)

    animation.start()

