import os
import subprocess
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QFileSystemWatcher,
    QItemSelectionModel,
    QMimeData,
    QPropertyAnimation,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    QVariantAnimation,
    Signal,
    Slot,
)
from PySide6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileIconProvider,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from core.clipboard import ClipboardHistory
from core.scanner import ScanWorker
from core.security import default_folders, local_path, safe_file
from core.settings import SettingsMixin
from ui.dialogs import Dialogs
from ui.file_grid import CardDelegate, Files
from ui.icons import file_icon, logo, toolbar_icon
from ui.themes import ThemeMixin


class Tray(QWidget, ThemeMixin, SettingsMixin):
    scan_request = Signal(object)
    def __init__(self):
        super().__init__(); self.setWindowTitle('QuickTray'); self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.settings=QSettings("QuickTray", "SecureEdition"); self.favourites=self.settings.value("favourites", [], type=list); self.auto_hide=self.settings.value("auto_hide", True, type=bool)
        self.setMinimumSize(330,125); self.resize(420,140); self.setWindowIcon(logo()); self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,self.settings.value('always_on_top',True,type=bool))
        defaults = default_folders()
        default_keys = {
            os.path.normcase(os.path.normpath(str(x)))
            for x in defaults
        }

        self.custom_folders = []
        known = set(default_keys)

        for x in self.settings.value("folders", [], type=list):
            key = os.path.normcase(os.path.normpath(x))
            if key not in known and local_path(x):
                self.custom_folders.append(Path(x))
                known.add(key)

        self.default_watch_folders = defaults

        self.disabled_folders = {
            self.folder_key(p)
            for p in self.settings.value(
                "disabled_folders", [], type=list
            )
        }

        self.folders = [
            p for p in self.configured_folders()
            if self.folder_key(p) not in self.disabled_folders
        ]

        self.settings.setValue(
            "folders", [str(x) for x in self.custom_folders]
        )
        self.favourites = [x for x in self.favourites if safe_file(x)]
        self.signature=None; self.offset=None; self.icons=QFileIconProvider()
        self.outer=QVBoxLayout(self); self.outer.setContentsMargins(1,1,1,1)
        from ui.motion_button import MotionButton
        self.buttons={}
        for name,tip,fn in [('add','Browse files',self.browse_files),('folders','Watched folders',self.show_watched_folders),('stack','Expand images',self.toggle_image_stack),('refresh','Refresh files',self.manual_refresh),('settings','Settings',self.bubble_menu)]:
            b=MotionButton(self); b.setFixedSize(28,28); b.setIconSize(QSize(16,16)); b.setToolTip(tip); b.setAccessibleName(tip); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(fn); self.buttons[name]=b
        self.spin_angle=0; self.spin_timer=QTimer(self); self.spin_timer.setInterval(25); self.spin_timer.timeout.connect(self.spin_step)
        self.files=Files(); self.files.setViewMode(QListWidget.ViewMode.IconMode); self.files.setFlow(QListWidget.Flow.LeftToRight); self.files.setWrapping(True); self.files.setIconSize(QSize(76,60)); self.files.setGridSize(QSize(110,100)); self.files.setResizeMode(QListWidget.ResizeMode.Adjust); self.files.setDragDropMode(QListWidget.DragDropMode.DragDrop); self.files.setDefaultDropAction(Qt.DropAction.CopyAction); self.files.setDragEnabled(True); self.files.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection); self.files.setHorizontalScrollMode(QListWidget.ScrollMode.ScrollPerPixel); self.files.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded); self.files.itemDoubleClicked.connect(self.open_file); self.files.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.files.customContextMenuRequested.connect(self.menu)
        self.files.setSpacing(0); self.files.setUniformItemSizes(True); self.files.setMovement(QListWidget.Movement.Snap); self.files.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.files.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerItem); self.files.setDragEnabled(True); self.files.setAcceptDrops(True); self.files.viewport().setAcceptDrops(True); self.files.setItemDelegate(CardDelegate(self.files)); self.files.layout_timer.start(0); self.files.setMouseTracking(True); self.files.setWordWrap(False); self.files.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.files.dropped.connect(lambda: self.hide_animated() if self.auto_hide else None)
        self.held_files = []
        self.unread_count = 0
        self._unread_keys = set()
        self._watched_inventory = None
        self._inventory_folders = None

        self.clipboard_history = ClipboardHistory(self)
        self.clipboard_history.entry_added.connect(
            self.notify_clipboard_entry
        )
        self.build_navigation()
        self.scan_signature = None
        self.last_scan = ([], {})
        self.files.files_received.connect(self.receive_files)
        self.count=QLabel(self); self.count.hide()
        self.layout_style = "shelf"
        self.settings.setValue("layout_style", "shelf")
        self.collapsed=False; self.panel=None; self.stack_open=False
        self.theme=self.settings.value('appearance','dark',type=str)
        self.build_layout()
        self.animation=QPropertyAnimation(self,b'windowOpacity',self); self.animation.setDuration(100); self.animation.setEasingCurve(QEasingCurve.Type.OutCubic); self.animation.finished.connect(self.animation_done); self.hiding=False
        self.theme=self.settings.value('appearance','dark',type=str)
        self.apply_theme()
        self.scanning=False; self.type_icons={}
        self.scan_thread=QThread(self); self.scan_worker=ScanWorker(); self.scan_worker.moveToThread(self.scan_thread)
        self.scan_request.connect(self.scan_worker.run,Qt.ConnectionType.QueuedConnection)
        self.scan_worker.finished.connect(self.apply_scan,Qt.ConnectionType.QueuedConnection)
        self.scan_thread.finished.connect(self.scan_worker.deleteLater); self.scan_thread.start()
        self.folder_watcher = QFileSystemWatcher(self)
        self.folder_watcher.directoryChanged.connect(
            self.schedule_folder_refresh
        )

        self.change_timer = QTimer(self)
        self.change_timer.setSingleShot(True)
        self.change_timer.setInterval(750)
        self.change_timer.timeout.connect(self.refresh)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(120000)

        self.refresh()
        screen=QApplication.primaryScreen().availableGeometry(); self.move(screen.center().x()-self.width()//2,screen.top()+35)
        geometry=self.settings.value('geometry_v9')
        if geometry is not None: self.restoreGeometry(geometry)
        if not self.settings.value("compact_layout_initialized", False, type=bool):
            self.resize(420,140)
            self.settings.setValue("compact_layout_initialized", True)
        self.resize(max(self.width(),360),max(self.height(),self.minimumHeight()))
        self.constrain_position(self.pos())

    def add_unread(self, kind, keys):
        if not getattr(self, "collapsed", False):
            return

        incoming = {
            (kind, key) for key in keys
        }

        new_keys = incoming - self._unread_keys

        if not new_keys:
            return

        self._unread_keys.update(new_keys)
        self.unread_count += len(new_keys)

        orb = getattr(self, "orb", None)

        if orb is not None:
            orb.setAccessibleName(
                f"Expand QuickTray, {self.unread_count} unread"
            )
            orb.setToolTip(
                f"{self.unread_count} new entries"
            )
            orb.update()

    def notify_clipboard_entry(self, key):
        self.add_unread("clipboard", [key])

    def clear_unread(self):
        self.unread_count = 0
        self._unread_keys.clear()

    def process_file_notifications(self, folders, paths):
        inventory = {
            os.path.normcase(os.path.normpath(path))
            for path in paths
        }

        folder_keys = frozenset(
            os.path.normcase(os.path.normpath(str(folder)))
            for folder in folders
        )

        previous = self._watched_inventory

        if (
            previous is not None
            and folder_keys == self._inventory_folders
        ):
            new_files = inventory - previous

            held = {
                os.path.normcase(os.path.normpath(path))
                for path in self.held_files
            }

            self.add_unread(
                "file", new_files - held
            )

        self._watched_inventory = inventory
        self._inventory_folders = folder_keys

    def receive_files(self, paths):
        known = {os.path.normcase(os.path.normpath(p))
                 for p in self.held_files}
        for path in paths:
            path = os.path.normpath(path)
            key = os.path.normcase(path)
            if safe_file(path) and key not in known:
                self.held_files.insert(0, path)
                known.add(key)
        self.held_files = self.held_files[:100]
        self.render_held_files()

    def render_held_files(self):
        recent, images = self.last_scan
        combined = []
        known = set()
        self.held_files = [p for p in self.held_files if safe_file(p)]

        for path in self.held_files:
            try:
                stamp = os.stat(path).st_mtime
            except OSError:
                continue
            key = os.path.normcase(os.path.normpath(path))
            combined.append((path, stamp))
            known.add(key)

        for path, stamp in recent:
            key = os.path.normcase(os.path.normpath(path))
            if key not in known:
                combined.append((path, stamp))
                known.add(key)

        self.render_files(combined, images)


    def build_navigation(self):
        from PySide6.QtWidgets import QButtonGroup, QLineEdit

        from ui.tray_surface import FluidNavigation
        self.nav = FluidNavigation(self)
        row = QHBoxLayout(self.nav)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)

        self.tab_group = QButtonGroup(self.nav)
        self.tab_group.setExclusive(True)
        self.nav_buttons = []

        for index, name in enumerate(("Files", "Clipboard")):
            button = QPushButton(name)
            button.setObjectName("navTab")
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.setCheckable(True)
            button.setFixedSize(48 if index == 0 else 76, 26)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.tab_group.addButton(button, index)
            self.nav_buttons.append(button)
            row.addWidget(button)

        self.nav.bind_buttons()

        from ui.tray_surface import FluidContentStack
        self.content_stack = FluidContentStack(self)
        self.content_stack.setMinimumSize(0, 0)
        self.content_stack.addWidget(self.files)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        from ui.design import Geometry
        from ui.motion import MotionChannel, reduced_motion_enabled

        class ClipboardSearch(QLineEdit):
            def __init__(field):
                super().__init__()

                field.focus_motion = MotionChannel(field, 0.0)
                field.focus_motion.changed.connect(
                    lambda _: field.update()
                )

            def sync_focus(field):
                field.focus_motion.set_reduced_motion(
                    reduced_motion_enabled()
                )

                field.focus_motion.animate(
                    1.0 if field.hasFocus() else 0.0,
                    120
                )

            def focusInEvent(field, event):
                super().focusInEvent(event)
                field.sync_focus()

            def focusOutEvent(field, event):
                super().focusOutEvent(event)
                field.sync_focus()

            def showEvent(field, event):
                super().showEvent(event)
                field.focus_motion.jump(
                    1.0 if field.hasFocus() else 0.0
                )

            def hideEvent(field, event):
                field.focus_motion.jump(0.0)
                super().hideEvent(event)

            def paintEvent(field, event):
                super().paintEvent(event)

                value = field.focus_motion.value

                if value <= 0:
                    return

                painter = QPainter(field)

                try:
                    painter.setRenderHint(
                        QPainter.RenderHint.Antialiasing
                    )

                    color = QColor(
                        "#9980f6"
                        if getattr(self, "dark", True)
                        else "#7359c7"
                    )

                    color.setAlphaF(
                        max(0.0, min(1.0, value))
                    )

                    painter.setPen(QPen(color, 1.0))
                    painter.setBrush(Qt.BrushStyle.NoBrush)

                    rect = QRectF(field.rect()).adjusted(
                        0.5, 0.5, -0.5, -0.5
                    )

                    painter.drawRoundedRect(
                        rect,
                        Geometry.CONTROL_RADIUS,
                        Geometry.CONTROL_RADIUS
                    )

                finally:
                    painter.end()

        self.clipboard_search = ClipboardSearch()
        self.clipboard_search.setObjectName("clipboardSearch")
        self.clipboard_search.setPlaceholderText(
            "Search clipboard..."
        )
        self.clipboard_search.setAccessibleName(
            "Search clipboard history"
        )
        self.clipboard_search.setClearButtonEnabled(True)
        self.clipboard_search.setFixedHeight(Geometry.ACTION_SIZE)
        self.clipboard_search.setMinimumWidth(0)
        from ui.design import Geometry, palette
        from ui.motion_button import MotionButton

        self.clipboard_pause = MotionButton(self)
        self.clipboard_clear = MotionButton(self)
        self.clipboard_search_button = MotionButton(self)
        self.clipboard_search_button.setIcon(
            toolbar_icon(
                "search",
                palette(getattr(self, "dark", True)).muted
            )
        )
        self.clipboard_search_button.setToolTip(
            "Search clipboard"
        )
        self.clipboard_search_button.setAccessibleName(
            "Search clipboard"
        )

        for button in (
            self.clipboard_pause,
            self.clipboard_clear,
            self.clipboard_search_button
        ):
            button.setFixedSize(Geometry.ACTION_SIZE, Geometry.ACTION_SIZE)
            button.setIconSize(
                QSize(Geometry.ICON_SIZE, Geometry.ICON_SIZE)
            )
            button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            button.setFocusPolicy(
                Qt.FocusPolicy.StrongFocus
            )

        self.clipboard_clear.setIcon(
            toolbar_icon("remove", palette(getattr(self, "dark", True)).muted)
        )

        def sync_capture_button():
            label = (
                "Resume clipboard capture"
                if self.clipboard_history.paused
                else "Pause clipboard capture"
            )
            self.clipboard_pause.setToolTip(label)
            self.clipboard_pause.setAccessibleName(label)
            self.clipboard_pause.setIcon(
                toolbar_icon(
                    "resume" if self.clipboard_history.paused
                    else "pause",
                    palette(getattr(self, "dark", True)).muted
                )
            )
            self.clipboard_pause.update()

        def toggle_capture():
            self.clipboard_history.toggle_pause()
            sync_capture_button()

        def clear_history(parent=None):
            if Dialogs.question(
                parent if parent is not None else self,
                "QuickTray",
                "Clear all clipboard history?"
            ) == Dialogs.StandardButton.Yes:
                self.clipboard_history.clear()

        self.clipboard_pause.clicked.connect(toggle_capture)
        self.clipboard_clear.clicked.connect(
            lambda checked=False: clear_history()
        )
        self.clear_clipboard_history = clear_history

        self.clipboard_clear.setToolTip(
            "Clear clipboard history"
        )
        self.clipboard_clear.setAccessibleName(
            "Clear clipboard history"
        )

        self.clipboard_history.updated.connect(
            sync_capture_button
        )

        sync_capture_button()

        self.clipboard_search.hide()
        self.clipboard_pause.hide()
        self.clipboard_clear.hide()
        self.clipboard_search_button.hide()

        self.clipboard_status = QLabel()
        from PySide6.QtWidgets import QSizePolicy

        self.clipboard_status.setMinimumWidth(0)
        self.clipboard_status.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Fixed
        )
        self.clipboard_status.setObjectName("muted")
        self.clipboard_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.clipboard_status.setParent(page)
        self.clipboard_status.hide()

        from ui.clipboard_view import ClipboardView
        self.clipboard_list = ClipboardView(self)
        self.clipboard_list.setObjectName("clipboardList")
        self.clipboard_list.setMinimumSize(0, 0)
        self.clipboard_list.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        self.clipboard_list.setToolTip(
            "Double-click an entry to copy"
        )
        self.clipboard_list.setIconSize(QSize(100, 68))
        self.clipboard_list.setTextElideMode(
            Qt.TextElideMode.ElideRight
        )
        self.clipboard_list.setVerticalScrollMode(
            QListWidget.ScrollMode.ScrollPerPixel
        )
        self.clipboard_list.setAccessibleName("Clipboard history")
        self.clipboard_list.itemActivated.connect(
            self.restore_clipboard_item
        )

        self.clipboard_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.clipboard_list.customContextMenuRequested.connect(
            self.clipboard_entry_menu
        )

        layout.addWidget(self.clipboard_list, 1)
        self.content_stack.addWidget(page)

        self.clipboard_search.textChanged.connect(
            self.update_clipboard_view
        )

        self.nav_buttons[0].setChecked(True)
        self.tab_group.idClicked.connect(self.switch_tab)
        self.clipboard_history.updated.connect(
            self.update_clipboard_view
        )

    def switch_tab(self, index):
        if index == self.content_stack.currentIndex():
            self.nav_buttons[index].setChecked(True)
            return

        if self.files.dragging:
            self.nav_buttons[
                self.content_stack.currentIndex()
            ].setChecked(True)
            return

        self.content_stack.switch_animated(index)
        self.nav_buttons[index].setChecked(True)
        self.nav.select(index)

        for name in ("add", "folders"):
            self.buttons[name].setVisible(index == 0)

        toolbar = getattr(self, "adaptive_toolbar", None)

        if toolbar is not None:
            toolbar.set_tab(index)

        self.buttons["add"].setEnabled(index == 0)
        self.buttons["folders"].setEnabled(index == 0)
        self.buttons["refresh"].setEnabled(index == 0)
        self.sync_stack_button()

        if index == 1:
            self.update_clipboard_view()
        else:
            self.files.layout_timer.start(0)

    def update_clipboard_view(self):
        from PySide6.QtGui import QImage

        if self.content_stack.currentIndex() != 1:
            return

        history = self.clipboard_history

        if not hasattr(self, "_clipboard_preview_cache"):
            self._clipboard_preview_cache = {}

        cache = self._clipboard_preview_cache
        active_keys = {
            entry["key"] for entry in history.entries
        }

        for stale_key in tuple(cache):
            if stale_key not in active_keys:
                del cache[stale_key]

        query = self.clipboard_search.text().strip().casefold()

        previous_query = getattr(
            self, "_previous_clipboard_query", ""
        )
        query_changed = query != previous_query
        self._previous_clipboard_query = query

        current = self.clipboard_list.currentItem()
        key = current.data(Qt.ItemDataRole.UserRole) if current else None
        scroll = self.clipboard_list.verticalScrollBar().value()
        horizontal_scroll = (
            self.clipboard_list.horizontalScrollBar().value()
        )

        before_positions = (
            self.clipboard_list.capture_entry_positions()
        )

        self.clipboard_list.setUpdatesEnabled(False)

        try:
            existing_items = {
                self.clipboard_list.item(i).data(
                    Qt.ItemDataRole.UserRole
                ): self.clipboard_list.item(i)
                for i in range(self.clipboard_list.count())
            }

            desired_items = []

            for entry in history.entries:
                entry_key = entry["key"]
                cached = cache.get(entry_key)

                if cached is None:
                    if entry["kind"] == "text":
                        text = entry["data"].decode("utf-8")

                        from ui.clipboard_view import (
                            classify_clipboard_text,
                            clipboard_preview,
                        )

                        display_kind = classify_clipboard_text(text)
                        preview = clipboard_preview(
                            text, display_kind
                        )

                        cached = (
                            display_kind,
                            preview,
                            text.casefold(),
                            QIcon()
                        )

                    else:
                        image = QImage.fromData(
                            entry["data"], "PNG"
                        )

                        if image.isNull():
                            continue

                        label = (
                            f"Image ({image.width()} x "
                            f"{image.height()})"
                        )

                        thumb = image.scaled(
                            160, 120,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation
                        )

                        cached = (
                            "image",
                            label,
                            label.casefold(),
                            QIcon(QPixmap.fromImage(thumb))
                        )

                    cache[entry_key] = cached

                display_kind, preview, searchable, icon = cached

                if query and query not in searchable:
                    continue

                item = QListWidgetItem(preview)
                item.setIcon(icon)

                item.setData(
                    Qt.ItemDataRole.UserRole, entry["key"]
                )

                from ui.clipboard_view import ROLE_KIND, ROLE_PINNED, ROLE_TIMESTAMP

                item.setData(ROLE_KIND, display_kind)
                item.setData(
                    ROLE_TIMESTAMP,
                    entry.get("timestamp")
                )
                item.setData(
                    ROLE_PINNED,
                    entry.get("pinned", False)
                )

                desired_items.append(item)

            desired_keys = {
                item.data(Qt.ItemDataRole.UserRole)
                for item in desired_items
            }

            # Remove entries no longer visible.
            for i in reversed(range(self.clipboard_list.count())):
                current_item = self.clipboard_list.item(i)

                if current_item.data(
                    Qt.ItemDataRole.UserRole
                ) not in desired_keys:
                    if not query_changed:
                        self.clipboard_list.capture_removed_entry(
                            current_item
                        )

                    self.clipboard_list.takeItem(i)

            # Insert, update or move existing cards.
            for position, candidate in enumerate(desired_items):
                entry_key = candidate.data(
                    Qt.ItemDataRole.UserRole
                )

                item = existing_items.get(entry_key)

                if item is None:
                    item = candidate
                    self.clipboard_list.insertItem(
                        position, item
                    )

                else:
                    item.setText(candidate.text())
                    item.setIcon(candidate.icon())

                    for role in (
                        ROLE_KIND,
                        ROLE_PINNED,
                        ROLE_TIMESTAMP
                    ):
                        item.setData(
                            role, candidate.data(role)
                        )

                    current_row = self.clipboard_list.row(item)

                    if current_row != position:
                        moved = self.clipboard_list.takeItem(
                            current_row
                        )

                        self.clipboard_list.insertItem(
                            position, moved
                        )

                if entry_key == key:
                    self.clipboard_list.setCurrentItem(item)

            total = len(history.entries)
            visible = self.clipboard_list.count()

            if visible:
                empty_state = None
            elif query:
                empty_state = "search"
            elif history.paused:
                empty_state = "paused"
            else:
                empty_state = "empty"

            self.clipboard_list.set_empty_state(
                empty_state
            )

            if query and not visible:
                status = "No matching items"
            elif query:
                status = f"{visible} of {total} items"
            elif total:
                status = f"{total} items"
            else:
                status = "No copied items yet"

            if history.paused:
                status = "Paused | " + status

            pinned = sum(
                e.get("pinned", False)
                for e in history.entries
            )

            if pinned:
                status += f" | {pinned} pinned"

            self.clipboard_status.setText(status)

            self.clipboard_list.verticalScrollBar().setValue(
                scroll
            )
            self.clipboard_list.horizontalScrollBar().setValue(
                horizontal_scroll
            )

        finally:
            self.clipboard_list.setUpdatesEnabled(True)

        if query_changed:
            self.animate_clipboard_results()

        else:
            self.clipboard_list.finish_entry_updates(
                before_positions
            )

    def animate_clipboard_results(self):
        from ui.motion import MotionChannel, reduced_motion_enabled

        viewport = self.clipboard_list.viewport()

        if not hasattr(self, "_clipboard_results_motion"):
            effect = QGraphicsOpacityEffect(viewport)
            effect.setOpacity(1.0)
            viewport.setGraphicsEffect(effect)

            self._clipboard_results_effect = effect
            self._clipboard_results_motion = MotionChannel(
                viewport, 1.0
            )

            self._clipboard_results_motion.changed.connect(
                effect.setOpacity
            )

        motion = self._clipboard_results_motion
        motion.set_reduced_motion(reduced_motion_enabled())

        if reduced_motion_enabled():
            motion.jump(1.0)
            return

        motion.jump(0.82)
        motion.animate(1.0, 140)

    def clipboard_entry_menu(self, pos):
        item = self.clipboard_list.itemAt(pos)

        if item is None:
            menu = QMenu(self)
            clear = menu.addAction(
                "Clear clipboard history"
            )
            clear.setEnabled(
                bool(self.clipboard_history.entries)
            )

            action = menu.exec(
                self.clipboard_list.viewport().mapToGlobal(pos)
            )

            if action == clear:
                self.clear_clipboard_history()

            return

        key = item.data(Qt.ItemDataRole.UserRole)
        history = self.clipboard_history

        entry = next(
            (e for e in history.entries if e["key"] == key),
            None
        )

        if entry is None:
            return

        menu = QMenu(self)
        copy = menu.addAction("Copy to clipboard")

        pin = menu.addAction(
            "Unpin entry" if entry.get("pinned", False)
            else "Pin entry"
        )

        menu.addSeparator()
        delete = menu.addAction("Delete entry")

        menu.addSeparator()

        clear = menu.addAction(
            "Clear clipboard history"
        )

        action = menu.exec(
            self.clipboard_list.viewport().mapToGlobal(pos)
        )

        if action is None:
            return

        if action == clear:
            self.clear_clipboard_history()
            return

        entry = next(
            (e for e in history.entries if e["key"] == key),
            None
        )

        if entry is None:
            return

        if action == copy:
            history.restore(entry)
            self.clipboard_list.show_copied_feedback(key)
            self.clipboard_status.setText(
                "Copied to clipboard"
            )

        elif action == pin:
            if not history.toggle_pin(key):
                self.clipboard_status.setText(
                    "Maximum 10 pinned entries"
                )

        elif action == delete:
            history.delete_entry(key)

    def restore_clipboard_item(self, item):
        key = item.data(Qt.ItemDataRole.UserRole)

        for entry in self.clipboard_history.entries:
            if entry["key"] == key:
                self.clipboard_history.restore(entry)
                self.clipboard_list.show_copied_feedback(key)
                self.clipboard_status.setText("Copied to clipboard")
                break


    def preserve_clipboard_controls(self):
        for widget in (
            self.clipboard_search,
            self.clipboard_search_button,
            self.clipboard_pause,
            self.clipboard_clear
        ):
            widget.hide()
            widget.setParent(self)

    def build_layout(self):
        from PySide6.QtWidgets import QLayout, QSizePolicy

        from ui import glass_shelf
        from ui.tray_surface import SatinPanel

        self.outer.setSizeConstraint(
            QLayout.SizeConstraint.SetNoConstraint
        )

        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)

        if self.collapsed:
            self.collapsed = False

        for widget in (self.content_stack, self.files):
            widget.setMinimumSize(0, 0)
            widget.setSizePolicy(
                QSizePolicy.Policy.Ignored,
                QSizePolicy.Policy.Ignored
            )
        if self.panel is not None:
            self.preserve_clipboard_controls()
            self.nav.setParent(self)
            self.content_stack.setParent(self)
            for button in self.buttons.values(): button.setParent(self)
            self.outer.removeWidget(self.panel); self.panel.hide(); self.panel.deleteLater()
        self.panel=SatinPanel(self); self.outer.addWidget(self.panel)
        layout=QVBoxLayout(self.panel); layout.setContentsMargins(10,8,10,6); layout.setSpacing(4)
        self.setMinimumSize(224, 140)
        self.setMaximumSize(16777215, 16777215)
        glass_shelf.build(self, layout)
        self.nav.show()
        self.content_stack.show()
        for button in self.buttons.values(): button.show()
        self.apply_theme()
        layout.invalidate()
        layout.activate()
        self.outer.invalidate()
        self.outer.activate()
        self.files.layout_timer.start(0)

        files_mode = self.content_stack.currentIndex() == 0

        for name in ("add", "folders"):
            self.buttons[name].setVisible(files_mode)

        toolbar = getattr(self, "adaptive_toolbar", None)

        if toolbar is not None:
            toolbar.separator.setVisible(
                files_mode and toolbar.mode == 0
            )

    def toggle_collapse(self):
        from ui.effects import animate_orb_transition

        animate_orb_transition(
            self, self._toggle_collapse_immediate
        )

    def _toggle_collapse_immediate(self):
        from PySide6.QtCore import QPoint, QSize

        from ui.glass_shelf import OrbButton, minimum_tray_height

        if (
            self.files.dragging
            or getattr(self.files, "_stack_animating", False)
        ):
            return

        if self.collapsed:
            self.clear_unread()
            center = self.geometry().center()

            screen = (
                QApplication.screenAt(center)
                or self.screen()
                or QApplication.primaryScreen()
            )

            area = screen.availableGeometry()

            width = min(
                self.expanded_size.width(),
                area.width()
            )

            height = min(
                area.height(),
                max(
                    self.expanded_size.height(),
                    minimum_tray_height(width)
                )
            )

            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)

            self.build_layout()
            self.resize(QSize(width, height))

            self.outer.activate()
            self.panel.layout().activate()
            self.adaptive_toolbar.grid.activate()

            logo = self.logo_control

            logo_offset = logo.mapTo(
                self, logo.rect().center()
            )

            self.constrain_position(
                center - logo_offset,
                center
            )

            self.files.layout_timer.start(0)
            self.refresh()
            return

        logo = self.logo_control
        anchor = logo.mapToGlobal(
            logo.rect().center()
        )

        self.expanded_size = self.size()
        self.expanded_geometry = self.saveGeometry()

        self.collapsed = True

        self.preserve_clipboard_controls()

        self.nav.setParent(self)
        self.nav.hide()

        self.content_stack.setParent(self)
        self.content_stack.hide()

        for button in self.buttons.values():
            button.setParent(self)
            button.hide()

        self.outer.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()

        self.panel = QWidget()
        self.outer.addWidget(self.panel)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.orb = OrbButton(self)
        self.orb.clicked.connect(self.toggle_collapse)
        layout.addWidget(self.orb)

        self.outer.invalidate()
        self.outer.activate()

        self.setFixedSize(56, 56)

        self.constrain_position(
            anchor - QPoint(28, 28),
            anchor
        )


    def bubble_menu(self):
        self._quicktray_menu(False)

    def orb_menu(self):
        if self.collapsed:
            self._quicktray_menu(True)

    def _quicktray_menu(self, orb=False):
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import QApplication, QMenu

        from ui.design import palette

        dark = self.dark
        colors = palette(dark)

        bg = colors.menu
        fg = colors.foreground
        border = colors.border
        hover = colors.hover
        icon_color = colors.muted

        menu = QMenu(self)
        menu.setMinimumWidth(200)
        menu.setWindowOpacity(1.0)

        menu.setStyleSheet(f"""
            QMenu {{
                background: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 6px;
                font-family: "Segoe UI Variable", "Segoe UI";
                font-size: 12px;
                font-weight: 400;
            }}

            QMenu::item {{
                background: transparent;
                padding: 7px 12px 7px 34px;
                min-height: 18px;
                margin: 1px 0;
                border-radius: 7px;
            }}

            QMenu::item:selected {{
                background: {hover};
                color: {fg};
            }}

            QMenu::item:disabled {{
                color: {icon_color};
                background: transparent;
            }}

            QMenu::icon {{
                left: 10px;
            }}

            QMenu::separator {{
                height: 1px;
                background: {border};
                margin: 5px 8px;
            }}
        """)

        def make_icon(kind):
            from ui.icons import toolbar_icon

            name = {
                "settings": "gear",
                "hide": "hide",
            }.get(kind, kind)

            return toolbar_icon(name, icon_color)

        expand = None
        hide = None
        refresh = None

        if orb:
            expand = menu.addAction(
                make_icon("expand"), "Expand tray"
            )

        settings = menu.addAction(
            make_icon("settings"), "Settings"
        )

        if orb:
            hide = menu.addAction(
                make_icon("hide"), "Hide QuickTray"
            )
        else:
            refresh = menu.addAction(
                make_icon("refresh"), "Refresh files"
            )
            refresh.setEnabled(
                self.content_stack.currentIndex() == 0
            )

        menu.addSeparator()

        exit_action = menu.addAction(
            make_icon("exit"), "Exit QuickTray"
        )

        # Use the monitor containing the menu button.
        button = (
            self.orb if orb
            else self.buttons["settings"]
        )
        anchor = button.mapToGlobal(
            button.rect().center()
        )

        screen = (
            QApplication.screenAt(anchor)
            or self.screen()
            or QApplication.primaryScreen()
        )

        area = screen.availableGeometry()
        tray = self.frameGeometry()

        menu.ensurePolished()
        size = menu.sizeHint()

        mw = max(200, size.width())
        mh = size.height()
        gap = 6

        # Available space around the tray.
        space = {
            "left": tray.left() - area.left(),
            "right": area.right() - tray.right(),
            "top": tray.top() - area.top(),
            "bottom": area.bottom() - tray.bottom()
        }

        required = {
            "left": mw + gap,
            "right": mw + gap,
            "top": mh + gap,
            "bottom": mh + gap
        }

        # Prefer opening inward from the nearest edge.
        opposite = {
            "left": "right",
            "right": "left",
            "top": "bottom",
            "bottom": "top"
        }

        nearest = min(space, key=space.get)
        preferred = opposite[nearest]

        order = [preferred]

        if tray.width() >= tray.height():
            order.extend(["bottom", "top", "right", "left"])
        else:
            order.extend(["right", "left", "bottom", "top"])

        order = list(dict.fromkeys(order))

        direction = next(
            (
                side for side in order
                if space[side] >= required[side]
            ),
            None
        )

        # Fallback for very restricted screen space.
        if direction is None:
            direction = max(
                space,
                key=lambda side:
                    space[side] - required[side]
            )

        if direction == "bottom":
            x = tray.right() - mw + 1
            y = tray.bottom() + gap + 1

        elif direction == "top":
            x = tray.right() - mw + 1
            y = tray.top() - mh - gap

        elif direction == "right":
            x = tray.right() + gap + 1
            y = anchor.y() - mh // 2

        else:
            x = tray.left() - mw - gap
            y = anchor.y() - mh // 2

        # Keep the menu inside the usable monitor area.
        x = max(
            area.left(),
            min(x, area.right() - mw + 1)
        )
        y = max(
            area.top(),
            min(y, area.bottom() - mh + 1)
        )

        action = menu.exec(QPoint(x, y))

        if action is None:
            return

        if action == settings:
            self.options()
        elif action == expand:
            self.toggle_collapse()
        elif action == hide:
            self.hide_animated()
        elif action == refresh:
            self.manual_refresh()
        elif action == exit_action:
            self.exit_app()

    def manual_refresh(self):
        self.spin_angle=0; self.spin_timer.start(); QTimer.singleShot(0,self.refresh)
    def spin_step(self):
        self.spin_angle+=30
        self.buttons['refresh'].setIcon(toolbar_icon('refresh',self.icon_color,self.spin_angle))
        if self.spin_angle>=360: self.spin_timer.stop()

    def exit_app(self):
        if not self.files.dragging: QApplication.instance().quit()

    def animation_done(self):
        if self.hiding: self.hide(); self.setWindowOpacity(1)
    def hide_animated(self):
        from ui.effects import cancel_orb_transition
        cancel_orb_transition(self)
        if not self.isVisible(): return
        self.animation.stop(); self.hiding=True; self.animation.setStartValue(self.windowOpacity()); self.animation.setEndValue(0.0); self.animation.start(); self.save()
    def show_animated(self):
        from ui.effects import cancel_orb_transition
        cancel_orb_transition(self)
        self.animation.stop(); self.hiding=False; self.refresh(); self.setWindowOpacity(0.0); self.show(); self.raise_(); self.activateWindow(); self.animation.setStartValue(0.0); self.animation.setEndValue(1.0); self.animation.start()


    def constrain_position(self, target, cursor=None):
        screen = (
            QApplication.screenAt(cursor)
            if cursor is not None
            else QApplication.screenAt(self.frameGeometry().center())
        )

        screen = (
            screen or self.screen()
            or QApplication.primaryScreen()
        )

        area = screen.availableGeometry()

        max_x = max(
            area.left(),
            area.right() - self.width() + 1
        )

        max_y = max(
            area.top(),
            area.bottom() - self.height() + 1
        )

        x = max(area.left(), min(target.x(), max_x))
        y = max(area.top(), min(target.y(), max_y))

        self.move(x, y)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.offset = (
                e.globalPosition().toPoint() - self.pos()
            )

    def mouseMoveEvent(self, e):
        if (
            self.offset is not None
            and e.buttons() & Qt.MouseButton.LeftButton
        ):
            cursor = e.globalPosition().toPoint()

            from ui.motion import drag_motion

            drag_motion(self).track(
                cursor - self.offset,
                cursor
            )

    def mouseReleaseEvent(self, e):
        if (
            e.button() == Qt.MouseButton.LeftButton
            and self.offset is not None
        ):
            from ui.motion import drag_motion

            motion = drag_motion(self)

            if motion.active:
                cursor = e.globalPosition().toPoint()
                motion.finish(cursor - self.offset, cursor)

        self.offset = None

    def pin(self):
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,not bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)); self.show()
    def browse_files(self):
        from ui.browser import show_browser
        show_browser(self)

    @staticmethod
    def folder_key(path):
        return os.path.normcase(os.path.normpath(str(path)))

    def configured_folders(self):
        folders = {}
        for path in self.default_watch_folders + self.custom_folders:
            folders.setdefault(self.folder_key(path), path)
        return list(folders.values())

    def apply_watched_folders(self):
        configured = self.configured_folders()
        known = {self.folder_key(p) for p in configured}

        self.disabled_folders.intersection_update(known)

        self.folders = [
            p for p in configured
            if self.folder_key(p) not in self.disabled_folders
        ]

        self.settings.setValue(
            "folders", [str(p) for p in self.custom_folders]
        )
        self.settings.setValue(
            "disabled_folders", sorted(self.disabled_folders)
        )
        self.settings.sync()

        self.scan_signature = None
        self.sync_folder_watcher()
        self.change_timer.start()

    def show_watched_folders(self):
        menu = QMenu(self)

        menu.addAction(
            f"Watched folders ({len(self.folders)} enabled)"
        ).setEnabled(False)

        menu.addSeparator()
        add = menu.addAction("Add watched folder")
        manage = menu.addAction("Manage watched folders")

        button = self.buttons["folders"]
        action = menu.exec(
            button.mapToGlobal(button.rect().bottomLeft())
        )

        if action == add:
            self.add_folder()
        elif action == manage:
            self.manage_watched_folders()

    def manage_watched_folders(self):
        from PySide6.QtCore import QEasingCurve, QRectF
        from PySide6.QtGui import QColor, QPainter, QPen
        from PySide6.QtWidgets import (
            QAbstractButton,
            QDialog,
            QFrame,
            QScrollArea,
            QSizePolicy,
        )

        dark = self.dark
        bg = "#232427" if dark else "#f8f8f9"
        card = "#2c2d30" if dark else "#ffffff"
        fg = "#f5f5fa" if dark else "#22222b"
        muted = "#a5a5ad" if dark else "#686872"
        border = "#414247" if dark else "#d9dae0"
        hover = "#37383c" if dark else "#eceef2"
        blue = "#9980f6" if dark else "#5842e1"
        from ui.motion import reduced_motion_enabled

        class FolderSwitch(QAbstractButton):
            def __init__(self, enabled):
                super().__init__()
                self.setCheckable(True)
                self.setChecked(enabled)
                self.setFixedSize(44, 28)
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                self.position = float(enabled)

                self.motion = QVariantAnimation(self)
                self.motion.setDuration(220)
                self.motion.setEasingCurve(
                    QEasingCurve.Type.OutCubic
                )
                self.motion.valueChanged.connect(self.move_thumb)
                self.toggled.connect(self.animate)

            def move_thumb(self, value):
                self.position = float(value)
                self.update()

            def animate(self, checked):
                self.motion.stop()
                if reduced_motion_enabled():
                    self.move_thumb(float(checked))
                    return
                self.motion.setStartValue(self.position)
                self.motion.setEndValue(float(checked))
                self.motion.start()

            def enterEvent(self, event):
                super().enterEvent(event)
                self.update()

            def leaveEvent(self, event):
                super().leaveEvent(event)
                self.update()

            def paintEvent(self, event):
                p = QPainter(self)
                p.setRenderHint(
                    QPainter.RenderHint.Antialiasing
                )

                if self.isDown():
                    p.translate(22, 14)
                    p.scale(0.94, 0.94)
                    p.translate(-22, -14)

                if self.underMouse():
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(96, 165, 250, 24))
                    p.drawRoundedRect(
                        QRectF(0, 0, 44, 28), 14, 14
                    )

                track = blue if self.isChecked() else (
                    "#383a3e" if dark else "#d1d5db"
                )

                p.setBrush(QColor(track))
                p.setPen(QPen(QColor(
                    blue if self.isChecked() else ("#55575d" if dark else "#9ca3af")
                ), 1))
                p.drawRoundedRect(
                    QRectF(4, 4, 36, 20), 10, 10
                )

                x = 8 + 16 * self.position

                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, 35))
                p.drawEllipse(QRectF(x, 8.5, 12, 12))

                p.setBrush(QColor(
                    "#ffffff" if self.isChecked()
                    else "#b6b7be"
                ))
                p.drawEllipse(QRectF(x, 8, 12, 12))

                if self.hasFocus():
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor(blue), 1))
                    p.drawRoundedRect(
                        QRectF(1, 2, 42, 24), 12, 12
                    )

                p.end()

        class RemoveButton(QPushButton):
            def __init__(self):
                super().__init__()
                self.setFixedSize(28, 28)

            def enterEvent(self, event):
                super().enterEvent(event)
                self.update()

            def leaveEvent(self, event):
                super().leaveEvent(event)
                self.update()

            def paintEvent(self, event):
                p = QPainter(self)
                p.setRenderHint(
                    QPainter.RenderHint.Antialiasing
                )

                hovered = self.underMouse()

                if hovered:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(232, 94, 102, 28))
                    p.drawRoundedRect(
                        QRectF(0, 0, 28, 28), 6, 6
                    )

                if self.isDown():
                    p.translate(14, 14)
                    p.scale(0.86, 0.86)
                    p.translate(-14, -14)

                p.translate(6, 6)
                p.scale(16 / 24, 16 / 24)

                pen = QPen(QColor(
                    "#f08087" if hovered else muted
                ))
                pen.setWidthF(1.7)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)

                shape = QPainterPath()
                shape.moveTo(4, 7)
                shape.lineTo(20, 7)

                shape.moveTo(9, 7)
                shape.lineTo(9, 4)
                shape.lineTo(15, 4)
                shape.lineTo(15, 7)

                shape.moveTo(6, 7)
                shape.lineTo(7, 20)
                shape.lineTo(17, 20)
                shape.lineTo(18, 7)

                shape.moveTo(10, 11)
                shape.lineTo(10, 16)

                shape.moveTo(14, 11)
                shape.lineTo(14, 16)

                p.drawPath(shape)
                p.end()

        dialog = QDialog(self)
        dialog.setObjectName("watchManager")
        dialog.setWindowTitle("QuickTray")
        dialog.setWindowIcon(self.windowIcon())
        dialog.setMinimumSize(480, 300)
        dialog.resize(580, 460)

        dialog.setStyleSheet(f"""
            QDialog#watchManager {{
                background: {bg};
                color: {fg};
                font-family: "Segoe UI";
            }}

            QLabel {{
                background: transparent;
                color: {fg};
                border: none;
                font-size: 12px;
            }}

            QLabel#watchTitle {{
                font-size: 20px;
                font-weight: 600;
            }}

            QLabel#watchName {{
                font-size: 13px;
                font-weight: 600;
            }}

            QLabel#watchPath {{
                font-size: 11px;
                color: {muted};
            }}

            QLabel#watchSection {{
                font-size: 12px;
                font-weight: 600;
                color: {muted};
            }}

            QFrame#watchGroup {{
                background: {card};
                border: 1px solid {border};
                border-radius: 10px;
            }}

            QFrame#watchRow {{
                background: transparent;
                border: none;
                border-radius: 6px;
            }}

            QFrame#watchRow:hover {{
                background: {hover};
            }}

            QFrame#watchDivider {{
                background: {border};
                border: none;
            }}

            QPushButton {{
                background: transparent;
                color: {fg};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 500;
            }}

            QPushButton:hover {{
                background: {hover};
                border-color: #838d9d;
            }}

            QPushButton:pressed {{
                background: {border};
            }}

            QPushButton#watchAdd {{
                background: #d4dce8;
                color: #283445;
                border: 1px solid #d4dce8;
                font-weight: 600;
            }}

            QPushButton#watchAdd:hover {{
                background: #e5ebf5;
            }}

            QPushButton#watchAdd:pressed {{
                background: #b8c6da;
            }}

            QPushButton#watchMore {{
                padding: 0px;
                font-size: 20px;
            }}

            QPushButton#watchRemove {{
                padding: 0px;
                border: 1px solid transparent;
                color: {muted};
            }}

            QPushButton#watchRemove:hover {{
                background: #a54b4b33;
                border-color: #a54b4b;
                color: #df777e;
            }}

            QScrollArea {{
                background: transparent;
                border: none;
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 3px;
                margin: 0px;
            }}

            QScrollBar::handle:vertical {{
                background: rgba(102, 104, 112, 85);
                border-radius: 2px;
                min-height: 24px;
            }}

            QScrollBar::handle:vertical:hover {{
                background: #777980;
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {{
                background: transparent;
            }}

            QMenu {{
                background: {card};
                color: {fg};
                border: 1px solid {border};
                padding: 4px;
                border-radius: 7px;
            }}

            QMenu::item {{
                padding: 8px 18px;
                border-radius: 4px;
            }}

            QMenu::item:selected {{
                background: {hover};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)

        heading = QVBoxLayout()
        heading.setSpacing(3)

        title = QLabel("Watched folders")
        title.setObjectName("watchTitle")
        heading.addWidget(title)

        status = QLabel()
        status.setObjectName("watchPath")
        heading.addWidget(status)

        header.addLayout(heading, 1)

        add = QPushButton("+  Add folder")
        add.setObjectName("watchAdd")
        add.setFixedHeight(34)
        add.setCursor(Qt.CursorShape.PointingHandCursor)

        more = QPushButton("...")
        more.setObjectName("watchMore")
        more.setFixedSize(34, 34)
        more.setToolTip("More options")
        more.setAccessibleName("More folder options")
        more.setCursor(Qt.CursorShape.PointingHandCursor)

        header.addWidget(add)
        header.addWidget(more)
        layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content = QWidget()
        content.setObjectName("watchContent")
        content.setStyleSheet(
            "QWidget#watchContent { background: transparent; }"
        )

        groups = QVBoxLayout(content)
        groups.setContentsMargins(0, 0, 0, 0)
        groups.setSpacing(8)

        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        def update_status():
            status.setText(
                f"{len(self.folders)} of "
                f"{len(self.configured_folders())} folders enabled"
            )

        def toggle_folder(key, checked):
            if checked:
                self.disabled_folders.discard(key)
            else:
                self.disabled_folders.add(key)

            self.apply_watched_folders()
            update_status()

        def remove_folder(key):
            self.custom_folders = [
                p for p in self.custom_folders
                if self.folder_key(p) != key
            ]
            self.disabled_folders.discard(key)
            self.apply_watched_folders()
            populate()

        def populate():
            position = scroll.verticalScrollBar().value()

            while groups.count():
                item = groups.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.deleteLater()

            for label, folders, custom in [
                ("Default folders",
                 self.default_watch_folders, False),
                ("Custom folders",
                 self.custom_folders, True)
            ]:
                unique = {}
                for folder in folders:
                    unique.setdefault(
                        self.folder_key(folder), folder
                    )

                section = QWidget()
                section_layout = QHBoxLayout(section)
                section_layout.setContentsMargins(2, 2, 2, 0)

                name = QLabel(label)
                name.setObjectName("watchSection")
                count = QLabel(str(len(unique)))
                count.setObjectName("watchSection")

                section_layout.addWidget(name)
                section_layout.addStretch()
                section_layout.addWidget(count)
                groups.addWidget(section)

                group = QFrame()
                group.setObjectName("watchGroup")

                rows = QVBoxLayout(group)
                rows.setContentsMargins(4, 4, 4, 4)
                rows.setSpacing(0)

                for index, (key, folder) in enumerate(
                    unique.items()
                ):
                    if index:
                        line = QFrame()
                        line.setObjectName("watchDivider")
                        line.setFixedHeight(1)
                        rows.addWidget(line)

                    enabled = key not in self.disabled_folders

                    row = QFrame()
                    row.setObjectName("watchRow")
                    row.setMinimumHeight(48)

                    row_layout = QHBoxLayout(row)
                    row_layout.setContentsMargins(8, 4, 8, 4)
                    row_layout.setSpacing(10)

                    icon = QLabel()
                    icon.setFixedSize(24, 24)
                    icon.setPixmap(
                        dialog.style().standardIcon(
                            QStyle.StandardPixmap.SP_DirIcon
                        ).pixmap(24, 24)
                    )
                    row_layout.addWidget(icon)

                    details = QWidget()
                    details.setMinimumWidth(0)
                    details_layout = QVBoxLayout(details)
                    details_layout.setContentsMargins(
                        0, 0, 0, 0
                    )
                    details_layout.setSpacing(2)

                    folder_name = QLabel(
                        Path(folder).name or str(folder)
                    )
                    folder_name.setObjectName("watchName")
                    folder_name.setTextFormat(
                        Qt.TextFormat.PlainText
                    )
                    folder_name.setToolTip(str(folder))

                    folder_path = QLabel(str(folder))
                    folder_path.setObjectName("watchPath")
                    folder_path.setTextFormat(
                        Qt.TextFormat.PlainText
                    )

                    for text_label in (folder_name, folder_path):
                        text_label.setSizePolicy(
                            QSizePolicy.Policy.Ignored,
                            QSizePolicy.Policy.Preferred
                        )
                        text_label.setMinimumWidth(0)

                    folder_path.setToolTip(str(folder))

                    details_layout.addWidget(folder_name)
                    details_layout.addWidget(folder_path)
                    row_layout.addWidget(details, 1)

                    switch = FolderSwitch(enabled)
                    switch.setAccessibleName(
                        f"Monitor {folder}"
                    )
                    switch.setToolTip(
                        "Enable or disable monitoring"
                    )
                    switch.toggled.connect(
                        lambda checked, k=key:
                            toggle_folder(k, checked)
                    )
                    row_layout.addWidget(switch)

                    if custom:
                        remove = RemoveButton()
                        remove.setObjectName("watchRemove")
                        remove.setFixedSize(28, 28)
                        remove.setToolTip(
                            "Remove watched folder"
                        )
                        remove.setAccessibleName(
                            f"Remove {folder} from monitoring"
                        )
                        remove.setCursor(
                            Qt.CursorShape.PointingHandCursor
                        )
                        remove.clicked.connect(
                            lambda checked=False, k=key:
                                remove_folder(k)
                        )
                        row_layout.addWidget(remove)
                    else:
                        space = QWidget()
                        space.setFixedWidth(28)
                        row_layout.addWidget(space)

                    rows.addWidget(row)

                if not unique:
                    empty = QLabel(
                        "No custom folders added" if custom
                        else "No default folders configured"
                    )
                    empty.setObjectName("watchPath")
                    empty.setContentsMargins(8, 10, 8, 10)
                    rows.addWidget(empty)

                groups.addWidget(group)

            groups.addStretch()
            update_status()
            groups.activate()
            scroll.verticalScrollBar().setValue(position)

        def add_folder():
            self.add_folder(dialog)
            populate()

        def restore_defaults():
            for folder in self.default_watch_folders:
                self.disabled_folders.discard(
                    self.folder_key(folder)
                )

            self.apply_watched_folders()
            populate()

        def show_more():
            menu = QMenu(dialog)
            restore = menu.addAction("Restore defaults")
            action = menu.exec(
                more.mapToGlobal(more.rect().bottomLeft())
            )
            if action == restore:
                restore_defaults()

        add.clicked.connect(add_folder)
        more.clicked.connect(show_more)

        populate()

        Dialogs.prepare(dialog, self)
        Dialogs.execute(dialog, self)

    def add_folder(self, parent=None):
        parent = parent if parent is not None else self

        p = Dialogs.getExistingDirectory(
            parent, "Watch a folder"
        )

        if not p:
            return

        if not local_path(p) or not Path(p).is_dir():
            Dialogs.warning(
                parent, "Folder unavailable",
                "Please select an accessible local folder."
            )
            return

        key = self.folder_key(p)
        known = {
            self.folder_key(x)
            for x in self.configured_folders()
        }

        if key in known:
            if key in self.disabled_folders:
                self.disabled_folders.discard(key)
                self.apply_watched_folders()

                Dialogs.information(
                    parent, "Watched folder",
                    "Folder monitoring enabled."
                )
            else:
                Dialogs.information(
                    parent, "Watched folder",
                    "This folder is already being watched."
                )
            return

        self.custom_folders.append(Path(p))
        self.apply_watched_folders()

        Dialogs.information(
            parent, "Folder added",
            "QuickTray is now watching this folder."
        )

    def sync_folder_watcher(self):
        desired = {
            os.path.normcase(os.path.normpath(str(p)))
            for p in self.folders
            if local_path(p) and Path(p).is_dir()
        }

        current = {
            os.path.normcase(os.path.normpath(p)): p
            for p in self.folder_watcher.directories()
        }

        remove = [
            p for key, p in current.items()
            if key not in desired
        ]

        add = sorted(desired - set(current))

        if remove:
            self.folder_watcher.removePaths(remove)

        if add:
            failed = self.folder_watcher.addPaths(add)
            if failed:
                print("Folder monitoring unavailable:", failed)

    def schedule_folder_refresh(self, path):
        self.change_timer.start()

    def refresh(self):
        if (getattr(self, "tray_transition", False)
                or self.files.dragging
                or QApplication.mouseButtons() & Qt.MouseButton.LeftButton
                or self.scanning):
            self.change_timer.start()
            return

        self.sync_folder_watcher()
        self.scanning = True
        self.scan_request.emit((tuple(self.folders),tuple(self.favourites),dict(self.scan_signature or [])))
    @Slot(object)
    def apply_scan(self, payload):
        self.scanning=False
        folders,favourites,result=payload
        if result is None: return
        if folders!=tuple(self.folders) or favourites!=tuple(self.favourites):
            QTimer.singleShot(0,self.refresh); return
        recent, images, inventory = result

        self.process_file_notifications(
            folders, inventory
        )

        self.last_scan = (recent, images)
        self.scan_signature = recent
        self.render_held_files()

    def retry_render(self):
        self._render_pending = False
        self.render_held_files()

    def render_files(self, recent, images):
        if recent == self.signature and self.files.count() == len(recent):
            return

        if (getattr(self, "tray_transition", False)
                or self.files.dragging
                or QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            if not getattr(self, "_render_pending", False):
                self._render_pending = True
                QTimer.singleShot(250, self.retry_render)
            return
        selected={i.data(Qt.ItemDataRole.UserRole) for i in self.files.selectedItems()}
        scroll=self.files.verticalScrollBar().value(); hscroll=self.files.horizontalScrollBar().value()
        current=self.files.currentItem(); current_path=current.data(Qt.ItemDataRole.UserRole) if current else None
        wanted={path for path,_ in recent}
        self.files.setUpdatesEnabled(False)
        try:
            for row in range(self.files.count()-1,-1,-1):
                if self.files.item(row).data(Qt.ItemDataRole.UserRole) not in wanted: self.files.takeItem(row)
            for row,(path,stamp) in enumerate(recent):
                existing=next((i for i in range(row,self.files.count()) if self.files.item(i).data(Qt.ItemDataRole.UserRole)==path),None)
                if existing is None:
                    item=QListWidgetItem(); item.setData(Qt.ItemDataRole.UserRole,path); self.files.insertItem(row,item); self.files.motion.arrive(path)
                elif existing!=row:
                    item=self.files.takeItem(existing); self.files.insertItem(row,item)
                else: item=self.files.item(row)
                if item.data(int(Qt.ItemDataRole.UserRole)+1)!=stamp:
                    item.setIcon(QIcon(QPixmap.fromImage(images[path])) if path in images else self.thumbnail(path)); item.setData(int(Qt.ItemDataRole.UserRole)+1,stamp)
                item.setText(("★ " if path in self.favourites else "")+Path(path).name); item.setToolTip(Path(path).name + "\n" + str(Path(path).parent))
                if path==current_path: self.files.setCurrentItem(item, QItemSelectionModel.SelectionFlag.NoUpdate)
                item.setSelected(path in selected)
            self.update_stack(); self.signature=recent; self.count.setText(f"{len(recent)} files" if recent else "No recent files")
            self.files.doItemsLayout(); self.files.verticalScrollBar().setValue(scroll); self.files.horizontalScrollBar().setValue(hscroll)
        finally:
            self.files.setUpdatesEnabled(True)
    def toggle_image_stack(self):
        from ui.menus import show_stack

        if self.buttons["stack"].isEnabled():
            show_stack(self)

    def sync_stack_button(self):
        from ui.icons import toolbar_icon
        from ui.menus import is_image

        if not hasattr(self, "content_stack"):
            return

        button = self.buttons["stack"]
        count = sum(
            is_image(
                self.files.item(i).data(
                    Qt.ItemDataRole.UserRole
                )
            )
            for i in range(self.files.count())
        )

        files_tab = self.content_stack.currentIndex() == 0
        expanded = getattr(self, "stack_open", False)
        dark = getattr(self, "dark", True)

        button.setVisible(
            files_tab and not getattr(
                self, "collapsed", False
            )
        )
        button.setEnabled(files_tab and count > 1)

        color = "#eeeeee" if dark else "#303038"

        if not expanded and count > 1:
            color = "#60A5FA" if dark else "#2563EB"

        if count < 2:
            color = "#777981"

        button.setIcon(toolbar_icon(
            "stack" if expanded else "unstack",
            color
        ))

        tip = (
            "Group images" if expanded
            else "Expand images"
        )

        if count < 2:
            tip = "At least two images required"

        button.setToolTip(tip)
        button.setAccessibleName(tip)

    def update_stack(self):
        from ui.menus import is_image

        role = Qt.ItemDataRole.UserRole
        stack_role = int(role) + 20
        fan_role = int(role) + 21
        images = []

        for row in range(self.files.count()):
            item = self.files.item(row)
            path = item.data(role)

            item.setData(stack_role, None)
            item.setData(fan_role, None)
            item.setHidden(False)
            item.setText(
                ("? " if path in self.favourites else "")
                + Path(path).name
            )
            item.setToolTip(
                Path(path).name + "\\n" + str(Path(path).parent)
            )

            if is_image(path):
                images.append(item)

        if not self.stack_open and len(images) > 1:
            leader = images[0]
            leader.setData(stack_role, len(images))
            leader.setText("Images")
            leader.setData(
                fan_role,
                [item.icon() for item in images[1:3]]
            )
            leader.setToolTip(
                f"{len(images)} images - click to expand"
            )

            for item in images:
                item.setSelected(False)

            for item in images[1:]:
                item.setHidden(True)

        self.sync_stack_button()
        self.files.viewport().update()

    def thumbnail(self,path):
        ext=Path(path).suffix.lower()
        if ext not in self.type_icons: self.type_icons[ext]=file_icon(path)
        return self.type_icons[ext]
    def open_file(self,item):
        if item.data(int(Qt.ItemDataRole.UserRole) + 20):
            from ui.menus import show_stack
            show_stack(self)
            return

        path=item.data(Qt.ItemDataRole.UserRole)
        if not safe_file(path): return
        if Dialogs.question(self,'Open file','Open this file in its associated application?\n'+Path(path).name) != QMessageBox.StandardButton.Yes: return
        from core.security import safe_open
        if not safe_open(path):
            Dialogs.warning(
                self, "QuickTray",
                "Direct opening is restricted for this file type."
            )
            return
        try: os.startfile(path)
        except OSError: pass
    def menu(self,pos):
        item=self.files.itemAt(pos)
        if not item: return

        if item.data(int(Qt.ItemDataRole.UserRole) + 20):
            from ui.menus import show_stack
            stack_menu = QMenu(self)
            expand = stack_menu.addAction("Expand image stack")
            action = stack_menu.exec(
                self.files.viewport().mapToGlobal(pos)
            )
            if action == expand:
                show_stack(self)
            return

        path = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)

        op = menu.addAction("Open")
        folder = menu.addAction("Show in File Explorer")

        menu.addSeparator()

        copy = menu.addAction("Copy file")
        cp = menu.addAction("Copy path")

        menu.addSeparator()

        fav = menu.addAction(
            "Unpin favourite" if path in self.favourites
            else "Pin favourite"
        )

        remove = None
        if path in self.held_files:
            menu.addSeparator()
            remove = menu.addAction("Remove from holding area")

        action = menu.exec(
            self.files.viewport().mapToGlobal(pos)
        )
        if action is None:
            return
        if remove is not None and action == remove:
            if path in self.held_files:
                self.held_files.remove(path)
            self.render_held_files()
            return
        if not safe_file(path): return
        if action==fav:
            if path in self.favourites: self.favourites.remove(path)
            else: self.favourites.append(path)
            self.save(); self.signature=None; self.refresh()
        elif action==op:
            for row in range(self.files.count()):
                current = self.files.item(row)
                if current.data(Qt.ItemDataRole.UserRole) == path:
                    self.open_file(current)
                    break
        elif action==folder: subprocess.Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe'),'/select,',path])
        elif action==copy:
            mime=QMimeData(); mime.setUrls([QUrl.fromLocalFile(path)]); QApplication.clipboard().setMimeData(mime)
        elif action==cp: QApplication.clipboard().setText(path)
