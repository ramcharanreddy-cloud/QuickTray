from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt
from ui.file_grid import DragHandle
from ui.effects import metallic_logo

def minimum_tray_height(width):
    return 160 if width >= 338 else 192


def build(tray, layout):
    from PySide6.QtWidgets import (
        QWidget, QGridLayout, QSizePolicy,
        QApplication, QPushButton
    )
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QIcon

    from ui.motion_button import MotionButton

    class LogoControl(MotionButton):
        def __init__(self):
            super().__init__(tray, logo=True)
            self.setIcon(QIcon(metallic_logo()))
            self.setIconSize(self.sizeHint())
            self.setFixedSize(30, 30)

            from PySide6.QtCore import QSize
            self.setIconSize(QSize(22, 22))

            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip(
                "Click to collapse | Drag to move QuickTray"
            )
            self.setAccessibleName("Collapse QuickTray")

            self.press_point = None
            self.moving = False
            self.clicked.connect(
                lambda: QTimer.singleShot(
                    0, tray.toggle_collapse
                )
            )

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.press_point = (
                    event.globalPosition().toPoint()
                )
                self.tray_origin = tray.pos()
                self.moving = False

            super().mousePressEvent(event)

        def mouseMoveEvent(self, event):
            if (
                self.press_point is not None
                and event.buttons() & Qt.MouseButton.LeftButton
            ):
                cursor = event.globalPosition().toPoint()
                delta = cursor - self.press_point

                if (
                    delta.manhattanLength()
                    >= QApplication.startDragDistance()
                ):
                    self.moving = True

                if self.moving:
                    self.setDown(False)
                    self.sync_motion()
                    from ui.motion import drag_motion

                    drag_motion(tray).track(
                        self.tray_origin + delta, cursor
                    )
                    event.accept()
                    return

            super().mouseMoveEvent(event)

        def mouseReleaseEvent(self, event):
            if self.moving and self.press_point is not None:
                from ui.motion import drag_motion

                cursor = event.globalPosition().toPoint()
                delta = cursor - self.press_point

                drag_motion(tray).finish(
                    self.tray_origin + delta, cursor
                )

            self.press_point = None

            if self.moving:
                self.moving = False
                self.reset_interaction()
                event.accept()
                return

            super().mouseReleaseEvent(event)


    class AdaptiveToolbar(QWidget):
        def __init__(self):
            super().__init__()

            self.grid = QGridLayout(self)
            self.grid.setContentsMargins(0, 0, 0, 0)
            self.grid.setSpacing(4)

            self.setSizePolicy(
                QSizePolicy.Policy.Ignored,
                QSizePolicy.Policy.Fixed
            )

            self.mark = LogoControl()
            tray.logo_control = self.mark

            self.file_controls = [
                tray.buttons[name]
                for name in (
                    "add", "folders", "stack", "settings"
                )
            ]

            self.clipboard_controls = [
                tray.clipboard_search_button,
                tray.clipboard_pause,
                tray.buttons["settings"]
            ]

            for widget in (
                self.mark,
                tray.nav,
                *self.file_controls,
                *self.clipboard_controls[:-1],
                tray.clipboard_search,
                tray.clipboard_clear
            ):
                widget.hide()
                widget.setParent(self)

            self.controls = self.file_controls
            self.search_open = False
            self.active_tab = tray.content_stack.currentIndex()

            from PySide6.QtGui import QShortcut, QKeySequence

            self.search_escape = QShortcut(
                QKeySequence("Escape"),
                self
            )

            self.search_escape.setContext(
                Qt.ShortcutContext.WidgetWithChildrenShortcut
            )

            self.search_escape.activated.connect(
                self.close_search
            )

            tray.clipboard_search.setParent(self)
            tray.clipboard_search.clear()
            tray.clipboard_search.hide()
            tray.clipboard_clear.hide()

            if not getattr(
                tray, "_search_dispatch_connected", False
            ):
                def dispatch_search():
                    if not tray.collapsed:
                        toolbar = getattr(
                            tray, "adaptive_toolbar", None
                        )
                        if toolbar is not None:
                            toolbar.toggle_search()

                tray.clipboard_search_button.clicked.connect(
                    dispatch_search
                )
                tray._search_dispatch_connected = True

            self.separator = QFrame(self)
            self.separator.setObjectName("toolbarDivider")
            self.separator.setFixedSize(1, 16)

            self.mode = None
            self.reflow()

        def resizeEvent(self, event):
            super().resizeEvent(event)
            self.reflow()

        def close_search(self):
            if self.search_open:
                self.toggle_search()

        def toggle_search(self):
            self.search_open = not self.search_open

            if not self.search_open:
                tray.clipboard_search.clear()

            self.mode = None
            self.reflow()

            if self.search_open:
                tray.clipboard_search.setFocus()

        def set_tab(self, index):
            self.active_tab = index
            self.search_open = False
            tray.clipboard_search.clear()
            self.mode = None
            self.reflow()

        def reflow(self):
            width = self.width()

            clipboard = self.active_tab == 1

            self.controls = (
                self.clipboard_controls
                if clipboard else self.file_controls
            )

            search_visible = clipboard and self.search_open

            search_button = tray.clipboard_search_button
            search_button.setProperty(
                "searchActive", search_visible
            )
            search_button.setToolTip(
                "Close search" if search_visible
                else "Search clipboard"
            )
            search_button.setAccessibleName(
                "Close clipboard search" if search_visible
                else "Search clipboard"
            )
            search_button.update()

            for button in self.file_controls[:-1]:
                button.setVisible(not clipboard)

            for button in self.clipboard_controls[:-1]:
                button.setVisible(clipboard)

            tray.clipboard_search.setVisible(search_visible)

            gap = self.grid.spacing()
            nav_width = 48 + 76 + 2

            standard_width = (
                self.mark.width()
                + nav_width
                + len(self.controls) * 30
                + self.separator.width()
                + gap * 7
                + (100 if search_visible else 0)
            )

            compact_width = (
                self.mark.width()
                + nav_width
                + gap * 3
            )

            mode = (
                0 if width >= standard_width
                else 1 if width >= compact_width
                else 2
            )

            layout_key = (
                mode,
                clipboard,
                search_visible,
                width < (380 if search_visible else 270) if clipboard else mode == 2
            )

            if layout_key == getattr(
                self, "_layout_key", None
            ) and self.mode is not None:
                return

            self._layout_key = layout_key
            self.mode = mode

            while self.grid.count():
                self.grid.takeAt(0)

            for col in range(10):
                self.grid.setColumnStretch(col, 0)

            self.mark.show()
            tray.nav.show()

            narrow = (
                width < (380 if search_visible else 270) if clipboard
                else mode == 2
            )

            from ui.icons import toolbar_icon

            color = getattr(
                tray, "icon_color", "#eeeeee"
            )

            for index, button in enumerate(
                tray.nav_buttons
            ):
                from PySide6.QtCore import QSize

                button.setText(
                    "" if narrow
                    else ("Files", "Clipboard")[index]
                )

                button.setIcon(
                    toolbar_icon(
                        ("nav_files", "nav_clipboard")[index],
                        color
                    ) if narrow else QIcon()
                )

                button.setIconSize(QSize(16, 16))

            tray.nav_buttons[0].setFixedSize(
                30 if narrow else 48, 30
            )
            tray.nav_buttons[1].setFixedSize(
                30 if narrow else 76, 30
            )

            for button in self.controls:
                button.setFixedSize(
                    24 if narrow else 30, 30
                )

            if clipboard:
                self.separator.hide()

                self.grid.addWidget(self.mark, 0, 0)

                tray.nav.show()

                tray.clipboard_search_button.show()

                if search_visible:
                    self.grid.addWidget(tray.nav, 0, 1)

                    tray.clipboard_search.setMaximumWidth(180)

                    self.grid.addWidget(
                        tray.clipboard_search, 0, 2,
                        Qt.AlignmentFlag.AlignRight
                    )
                    self.grid.setColumnStretch(2, 1)

                    self.grid.addWidget(
                        tray.clipboard_search_button, 0, 3
                    )

                else:
                    self.grid.addWidget(tray.nav, 0, 1)
                    self.grid.setColumnStretch(2, 1)

                    self.grid.addWidget(
                        tray.clipboard_search_button, 0, 3
                    )

                self.grid.addWidget(
                    tray.clipboard_pause, 0, 4
                )

                self.grid.addWidget(
                    tray.buttons["settings"], 0, 5
                )

                for button in self.clipboard_controls:
                    button.setFixedSize(30, 30)

                self.setFixedHeight(38)

            elif mode == 0:
                self.grid.addWidget(self.mark, 0, 0)
                self.grid.addWidget(tray.nav, 0, 1)
                self.grid.setColumnStretch(2, 1)

                for i, button in enumerate(self.controls[:-1]):
                    self.grid.addWidget(button, 0, i + 3)

                self.grid.addWidget(
                    self.separator, 0, 6,
                    Qt.AlignmentFlag.AlignCenter
                )
                self.grid.addWidget(
                    self.controls[-1], 0, 7
                )
                self.separator.setVisible(
                    tray.content_stack.currentIndex() == 0
                )

                self.setFixedHeight(38)

            else:
                self.separator.hide()
                self.grid.addWidget(self.mark, 0, 0)

                self.grid.addWidget(
                    tray.nav, 0, 1, 1, 3,
                    Qt.AlignmentFlag.AlignCenter
                )

                for i, button in enumerate(self.controls):
                    self.grid.addWidget(
                        button, 1, i,
                        Qt.AlignmentFlag.AlignCenter
                    )

                for col in range(4):
                    self.grid.setColumnStretch(col, 1)

                self.setFixedHeight(64)

            self.grid.invalidate()
            self.updateGeometry()


    layout.setContentsMargins(8, 6, 8, 5)
    layout.setSpacing(3)

    toolbar = AdaptiveToolbar()

    refresh_holder = QWidget(toolbar)
    refresh_holder.hide()
    tray.buttons["refresh"].setParent(refresh_holder)

    tray.buttons["settings"].setToolTip("More")
    tray.buttons["settings"].setAccessibleName(
        "More actions"
    )
    tray.adaptive_toolbar = toolbar

    layout.addWidget(toolbar)
    layout.addWidget(tray.content_stack, 1)

    footer = QHBoxLayout()
    footer.setSpacing(2)
    footer.addStretch()

    handle = DragHandle("")
    handle.setObjectName("handle")
    handle.setFixedSize(34, 5)
    handle.setCursor(Qt.CursorShape.SizeAllCursor)
    handle.setToolTip("Drag to move QuickTray")

    footer.addWidget(handle)
    footer.addStretch()
    footer.addWidget(TrayResizeHandle(tray))

    layout.addLayout(footer)




from PySide6.QtWidgets import QPushButton
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from ui.icons import logo


class OrbButton(QPushButton):
    def __init__(self, tray):
        super().__init__()
        self.tray = tray
        self.setFixedSize(54, 54)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Expand QuickTray")
        self.setAccessibleName("Expand QuickTray")
        self.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.customContextMenuRequested.connect(
            lambda position: self.tray.orb_menu()
        )
        self.setStyleSheet("background:transparent;border:0;")
        self.pixmap = logo().pixmap(32, 32)

        from PySide6.QtCore import (
            QVariantAnimation, QEasingCurve
        )

        self.visual_scale = 1.0
        self._orb_press = None
        self._orb_dragging = False
        self.scale_animation = QVariantAnimation(self)
        self.scale_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )
        self.scale_animation.valueChanged.connect(
            self.update_scale
        )

    def update_scale(self, value):
        self.visual_scale = float(value)
        self.update()

    def animate_scale(self, target, duration=150):
        from ui.motion import reduced_motion_enabled

        self.scale_animation.stop()

        if reduced_motion_enabled():
            self.update_scale(1.0)
            return
        self.scale_animation.setStartValue(
            self.visual_scale
        )
        self.scale_animation.setEndValue(target)
        self.scale_animation.setDuration(duration)
        self.scale_animation.start()

    def enterEvent(self, event):
        if not getattr(self, "_orb_dragging", False):
            self.animate_scale(1.06)

        super().enterEvent(event)

    def leaveEvent(self, event):
        self.animate_scale(1.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._orb_press = event.globalPosition().toPoint()
            self._orb_origin = self.tray.pos()
            self._orb_dragging = False
            self.animate_scale(0.94, 100)

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        from PySide6.QtWidgets import QApplication

        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self._orb_press is not None
        ):
            cursor = event.globalPosition().toPoint()
            delta = cursor - self._orb_press

            if delta.manhattanLength() >= QApplication.startDragDistance():
                self._orb_dragging = True

            if self._orb_dragging:
                from ui.motion import drag_motion

                if not drag_motion(self.tray).active:
                    self.animate_scale(1.05, 120)

                self.setDown(False)

                drag_motion(self.tray).track(
                    self._orb_origin + delta,
                    cursor
                )
                event.accept()
                return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.animate_scale(
            1.06 if self.underMouse() else 1.0
        )

        if (
            event.button() == Qt.MouseButton.LeftButton
            and getattr(self, "_orb_dragging", False)
        ):
            from ui.motion import drag_motion

            cursor = event.globalPosition().toPoint()
            delta = cursor - self._orb_press

            drag_motion(self.tray).finish(
                self._orb_origin + delta,
                cursor
            )

            self._orb_dragging = False
            self._orb_press = None
            self.animate_scale(1.0, 180)
            self.setDown(False)
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self._orb_press = None
            self._orb_dragging = False

        super().mouseReleaseEvent(event)

    def reset_orb_interaction(self):
        if getattr(self, "_orb_dragging", False):
            from ui.motion import drag_motion
            drag_motion(self.tray).cancel()

        self._orb_press = None
        self._orb_dragging = False
        self.setDown(False)
        self.scale_animation.stop()
        self.update_scale(1.0)

    def hideEvent(self, event):
        self.reset_orb_interaction()
        super().hideEvent(event)

    def event(self, event):
        from PySide6.QtCore import QEvent

        result = super().event(event)

        if hasattr(self, "scale_animation"):
            if event.type() in (
                QEvent.Type.WindowDeactivate,
                QEvent.Type.UngrabMouse
            ):
                self.reset_orb_interaction()

        return result

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        dark = self.tray.dark
        bg = QColor("#232427" if dark else "#f8f8f9")
        bg.setAlpha(204)

        border = QColor("#505156" if dark else "#c7c9cf")

        p.setBrush(bg)
        p.setPen(QPen(border, 1))
        p.drawEllipse(QRectF(1, 1, 52, 52))

        size = 32 * self.visual_scale
        offset = (54 - size) / 2

        p.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        p.drawPixmap(
            QRectF(offset, offset, size, size),
            self.pixmap,
            QRectF(self.pixmap.rect())
        )

        count = getattr(self.tray, "unread_count", 0)

        if count > 0:
            from PySide6.QtGui import QFont

            label = "99+" if count > 99 else str(count)

            width = 19 if count < 10 else (
                24 if count < 100 else 29
            )

            badge = QRectF(
                53 - width, 1, width, 19
            )

            p.setBrush(QColor("#dc353f"))
            p.setPen(QPen(
                QColor("#232427" if dark else "#f8f8f9"),
                1.5
            ))

            p.drawRoundedRect(badge, 9.5, 9.5)

            font = QFont("Segoe UI")
            font.setPixelSize(10)
            font.setBold(True)

            p.setFont(font)
            p.setPen(QColor("#ffffff"))

            p.drawText(
                badge,
                Qt.AlignmentFlag.AlignCenter,
                label
            )

        p.end()




class TrayResizeHandle(QLabel):
    def __init__(self, tray):
        super().__init__()
        self.tray = tray
        self.setFixedSize(18, 18)
        self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        self.setToolTip("Drag to resize QuickTray")
        self.origin = None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(
            "#b6b7be" if self.tray.dark else "#686970"
        )
        p.setPen(QPen(color, 1.7))

        for offset in (4, 8, 12):
            p.drawLine(17-offset, 17, 17, 17-offset)

        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.globalPosition().toPoint()
            self.original_size = self.tray.size()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.origin is None or self.tray.collapsed:
            return

        if not event.buttons() & Qt.MouseButton.LeftButton:
            return

        delta = event.globalPosition().toPoint() - self.origin
        screen = self.tray.screen()
        area = screen.availableGeometry()

        max_w = max(
            self.tray.minimumWidth(),
            area.right() - self.tray.x() + 1
        )

        max_h = max(
            self.tray.minimumHeight(),
            area.bottom() - self.tray.y() + 1
        )

        width = max(
            self.tray.minimumWidth(),
            min(max_w, self.original_size.width() + delta.x())
        )

        required_height = minimum_tray_height(width)

        height = min(
            max_h,
            max(
                required_height,
                self.original_size.height() + delta.y()
            )
        )

        if height < required_height:
            event.accept()
            return

        self.tray.resize(width, height)
        self.tray.files.layout_timer.start(0)
        event.accept()

    def mouseReleaseEvent(self, event):
        self.origin = None
        self.tray.files.layout_timer.start(0)
        event.accept()

