"""Adaptive horizontal clipboard cards for QuickTray."""

from PySide6.QtCore import Qt, QSize, QRectF, QTimer, QEvent
from PySide6.QtGui import (
    QColor, QPainter, QPen, QFont,
    QTextLayout, QTextOption,
)
from PySide6.QtWidgets import (
    QListWidget,
    QListView,
    QStyledItemDelegate,
    QStyle,
)

from ui.design import Geometry, Spacing, Typography, palette
from ui.icons import toolbar_icon
from urllib.parse import urlsplit, unquote
import re


ROLE_KIND = int(Qt.ItemDataRole.UserRole) + 1
ROLE_PINNED = int(Qt.ItemDataRole.UserRole) + 2
ROLE_TIMESTAMP = int(Qt.ItemDataRole.UserRole) + 3


def format_clipboard_age(timestamp):
    import time

    if timestamp is None:
        return ""

    seconds = max(0, int(time.time() - timestamp))

    if seconds < 60:
        return "Now"

    if seconds < 3600:
        return f"{seconds // 60}m ago"

    if seconds < 86400:
        return f"{seconds // 3600}h ago"

    return f"{seconds // 86400}d ago"



def classify_clipboard_text(text):
    value = text.strip()

    if re.fullmatch(r"https?://[^\s]+", value, re.I):
        try:
            url = urlsplit(value)

            if url.hostname:
                return "link"
        except ValueError:
            pass

    lines = value.splitlines()

    if len(lines) >= 2:
        declaration = re.search(
            r"(?m)^\s*(def |class |function |import |from .+ import )",
            value
        )

        indentation = any(
            line.startswith(("    ", "\t"))
            for line in lines[1:]
        )

        if declaration and indentation:
            return "code"

        if declaration and re.search(r"[{};]", value):
            return "code"

    return "text"


def clipboard_preview(text, kind):
    if kind == "link":
        url = urlsplit(text.strip())
        path = unquote(url.path.rstrip("/"))
        final_part = path.rsplit("/", 1)[-1]

        return (
            url.hostname + "\n/" + final_part
            if final_part else url.hostname
        )

    if kind == "code":
        return text.expandtabs(4)[:500]

    preview = " ".join(text.split())

    return (
        preview[:177] + "..."
        if len(preview) > 180 else preview
    )


def card_action_rects(rect):
    rect = QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)

    padding = min(
        Spacing.CONTENT,
        max(2, int(rect.height() / 8))
    )

    content = rect.adjusted(
        padding, padding, -padding, -padding
    )

    if content.height() < 36:
        return {}

    y = content.bottom() - 24
    right = content.right()

    return {
        "copy": QRectF(right - 50, y, 24, 24),
        "remove": QRectF(right - 24, y, 24, 24)
    }


class ClipboardCardDelegate(QStyledItemDelegate):

    def sizeHint(self, option, index):
        return self.parent().card_size

    def paint(self, painter, option, index):
        view = self.parent()
        dark = getattr(view.tray, "dark", True)
        colors = palette(dark)

        rect = QRectF(option.rect).adjusted(
            0.5, 0.5, -0.5, -0.5
        )

        if rect.width() < 12 or rect.height() < 12:
            return

        selected = bool(
            option.state & QStyle.StateFlag.State_Selected
        )
        hovered = (
            view.hovered_card_key is not None
            and view.hovered_card_key
            == index.data(Qt.ItemDataRole.UserRole)
        )
        focused = bool(
            option.state & QStyle.StateFlag.State_HasFocus
        )

        selected = selected and view.keyboard_navigation
        focused = focused and view.keyboard_navigation

        key = index.data(Qt.ItemDataRole.UserRole)

        copied = (
            view.copied_motion.value
            if key == view.copied_key else 0.0
        )

        lift = view.card_motion(
            key,
            "lift",
            1.0 if hovered else 0.0,
            180
        )

        pressed = view.pressed_card_key == key

        press = view.card_motion(
            key,
            "press",
            1.0 if pressed else 0.0,
            90 if pressed else 140
        )

        arrival = view.transition_value(
            key, "arrival"
        )

        movement = view.transition_value(
            key, "move"
        )

        offset = view.transition_offsets.get(key)

        kind = index.data(ROLE_KIND)
        pinned = bool(index.data(ROLE_PINNED))
        text = str(
            index.data(Qt.ItemDataRole.DisplayRole) or ""
        )

        painter.save()

        try:
            painter.setClipRect(
                view.viewport().rect()
            )

            if offset is not None:
                painter.translate(
                    offset.x() * (1.0 - movement),
                    offset.y() * (1.0 - movement)
                )

            center = rect.center()

            scale = (
                (1.0 - 0.03 * press)
                * (0.94 + 0.06 * arrival)
            )

            painter.setOpacity(arrival)

            painter.translate(
                center.x(),
                center.y()
                - 3.0 * lift
                + 7.0 * (1.0 - arrival)
            )
            painter.scale(scale, scale)
            painter.translate(
                -center.x(),
                -center.y()
            )
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform
            )

            background = QColor(
                colors.selected if selected
                else colors.hover if hovered
                else colors.menu
            )

            accent = QColor(
                "#9980f6" if dark else "#5842e1"
            )

            painter.setBrush(background)
            painter.setPen(QPen(
                accent if selected else QColor(colors.border),
                1
            ))

            painter.drawRoundedRect(
                rect,
                Geometry.CARD_RADIUS,
                Geometry.CARD_RADIUS
            )

            if focused:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(accent, 2))
                painter.drawRoundedRect(
                    rect.adjusted(2, 2, -2, -2),
                    Geometry.CARD_RADIUS - 2,
                    Geometry.CARD_RADIUS - 2
                )

            padding = min(
                Spacing.CONTENT,
                max(2, int(rect.height() / 8))
            )

            content = rect.adjusted(
                padding, padding, -padding, -padding
            )

            if content.height() < 10:
                return

            painter.setClipRect(content)

            metadata = QFont(Typography.FAMILY)
            metadata.setPixelSize(Typography.METADATA)

            body = QFont(Typography.FAMILY)
            body.setPixelSize(Typography.BODY)

            show_footer = content.height() >= 36

            preview = QRectF(content)

            if show_footer:
                footer = QRectF(
                    content.left(),
                    content.bottom() - 24,
                    content.width(),
                    24
                )

                preview.setBottom(footer.top() - 4)

                painter.setFont(metadata)
                painter.setPen(QColor(colors.muted))

                label = format_clipboard_age(
                    index.data(ROLE_TIMESTAMP)
                )

                painter.save()

                painter.setOpacity(1.0 - copied)
                painter.drawText(
                    footer,
                    Qt.AlignmentFlag.AlignLeft
                    | Qt.AlignmentFlag.AlignVCenter,
                    label
                )

                if copied > 0:
                    painter.setOpacity(copied)
                    painter.setPen(QColor(colors.foreground))
                    painter.drawText(
                        footer,
                        Qt.AlignmentFlag.AlignLeft
                        | Qt.AlignmentFlag.AlignVCenter,
                        "Copied"
                    )

                painter.restore()

                actions = card_action_rects(option.rect)

                visibility = view.action_visibility(
                    key,
                    hovered or selected or focused or copied > 0
                )

                if visibility > 0:
                    for name, target in actions.items():
                        icon_rect = QRectF(
                            target.center().x() - 7,
                            target.center().y() - 7,
                            14, 14
                        )

                        painter.save()

                        action_pressed = (
                            view.pressed_action_key
                            == (key, name)
                        )

                        action_press = view.card_motion(
                            key,
                            name + "_press",
                            1.0 if action_pressed else 0.0,
                            90 if action_pressed else 140
                        )

                        action_scale = (
                            1.0 - 0.09 * action_press
                        )

                        action_center = target.center()

                        painter.translate(action_center)
                        painter.scale(
                            action_scale, action_scale
                        )
                        painter.translate(-action_center)

                        painter.setOpacity(visibility)

                        if name == "copy":
                            painter.setOpacity(
                                visibility * (1.0 - copied)
                            )

                        toolbar_icon(
                            name, colors.muted
                        ).paint(
                            painter,
                            icon_rect.toAlignedRect()
                        )

                        if name == "copy" and copied > 0:
                            painter.setOpacity(
                                visibility * copied
                            )

                            toolbar_icon(
                                "check", colors.foreground
                            ).paint(
                                painter,
                                icon_rect.toAlignedRect()
                            )

                        painter.restore()

                elif pinned:
                    toolbar_icon("pin", colors.muted).paint(
                        painter,
                        QRectF(
                            footer.right() - 14,
                            footer.center().y() - 7,
                            14, 14
                        ).toAlignedRect()
                    )

            if kind == "image":
                icon = index.data(
                    Qt.ItemDataRole.DecorationRole
                )

                if icon is not None and preview.height() > 0:
                    icon.paint(
                        painter,
                        preview.toAlignedRect(),
                        Qt.AlignmentFlag.AlignCenter
                    )

            else:
                if kind == "code":
                    body.setFamily("Consolas")

                painter.setFont(body)
                painter.setPen(
                    accent if kind == "link"
                    else QColor(colors.foreground)
                )

                from PySide6.QtCore import QPointF

                metrics = painter.fontMetrics()
                line_height = max(
                    Typography.BODY * 1.45,
                    metrics.height()
                )

                max_lines = min(
                    3,
                    int(preview.height() / line_height)
                )

                if max_lines < 1:
                    return

                text = text.replace("\r\n", "\n")
                text = text.replace("\r", "\n")

                paragraphs = text.split("\n")
                rendered = []

                for paragraph in paragraphs:
                    layout = QTextLayout(paragraph, body)

                    options = QTextOption()
                    options.setWrapMode(
                        QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere
                    )
                    layout.setTextOption(options)

                    layout.beginLayout()

                    if not paragraph:
                        rendered.append((None, None, ""))

                    while True:
                        line = layout.createLine()

                        if not line.isValid():
                            break

                        line.setLineWidth(preview.width())
                        rendered.append((layout, line, paragraph))

                        if len(rendered) > max_lines:
                            break

                    layout.endLayout()

                    if len(rendered) > max_lines:
                        break

                overflow = len(rendered) > max_lines

                for i, (layout, line, paragraph) in enumerate(
                    rendered[:max_lines]
                ):
                    x = preview.left()
                    y = preview.top() + i * line_height

                    if line is None:
                        continue

                    if overflow and i == max_lines - 1:
                        start = line.textStart()
                        length = line.textLength()

                        segment = paragraph[start:start + length]
                        segment = metrics.elidedText(
                            segment.rstrip() + "\u2026",
                            Qt.TextElideMode.ElideRight,
                            int(preview.width())
                        )

                        painter.drawText(
                            QPointF(x, y + metrics.ascent()),
                            segment
                        )
                    else:
                        line.setPosition(QPointF(0, 0))
                        line.draw(painter, QPointF(x, y))

        finally:
            painter.restore()


class ClipboardView(QListWidget):

    def __init__(self, tray):
        super().__init__()

        self.tray = tray

        from ui.motion import MotionChannel

        self.empty_state = None
        self.pending_empty_state = None
        self.empty_clear_rect = QRectF()

        self.empty_motion = MotionChannel(self, 0.0)
        self.empty_motion.changed.connect(
            lambda _: self.viewport().update()
        )
        self.empty_motion.settled.connect(
            self.finish_empty_transition
        )

        self.transition_channels = {}
        self.transition_offsets = {}
        self.removal_snapshots = []

        self.scrollbar_motion = MotionChannel(self, 0.0)

        self.scrollbar_timer = QTimer(self)
        self.scrollbar_timer.setSingleShot(True)
        self.scrollbar_timer.setInterval(800)

        self.scrollbar_timer.timeout.connect(
            self.fade_scrollbars
        )

        self.scrollbar_motion.changed.connect(
            self.paint_scrollbar_style
        )

        for bar in (
            self.horizontalScrollBar(),
            self.verticalScrollBar()
        ):
            bar.installEventFilter(self)

            bar.valueChanged.connect(
                self.reveal_scrollbars
            )

            bar.sliderPressed.connect(
                self.reveal_scrollbars
            )

            bar.sliderReleased.connect(
                self.reveal_scrollbars
            )

        self.paint_scrollbar_style(0.0)

        self.action_channels = {}
        self.card_motion_channels = {}
        self.hovered_card_key = None
        self.keyboard_navigation = False
        self._pressed_card_action = None
        self._pressed_clear_search = False
        self.pressed_card_key = None
        self.pressed_action_key = None
        self.copied_key = None
        self.copied_motion = MotionChannel(self, 0.0)
        self.copied_motion.changed.connect(
            lambda _: self.viewport().update()
        )
        self.copied_motion.settled.connect(
            self.finish_copied_motion
        )

        self.copied_timer = QTimer(self)
        self.copied_timer.setSingleShot(True)
        self.copied_timer.timeout.connect(
            self.hide_copied_feedback
        )

        self.card_size = QSize(
            Geometry.CLIPBOARD_WIDTH,
            Geometry.CLIPBOARD_HEIGHT
        )

        self.setViewMode(QListView.ViewMode.IconMode)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setWrapping(False)
        self.setDragEnabled(False)
        self.setMouseTracking(True)
        self.setUniformItemSizes(True)

        self.setSpacing(Spacing.CONTENT // 2)

        self.setHorizontalScrollMode(
            QListView.ScrollMode.ScrollPerPixel
        )

        self.setVerticalScrollMode(
            QListView.ScrollMode.ScrollPerPixel
        )

        self.setItemDelegate(ClipboardCardDelegate(self))

        self.layout_timer = QTimer(self)
        self.layout_timer.setSingleShot(True)
        self.layout_timer.timeout.connect(self.refresh_layout)

        self.viewport().installEventFilter(self)

        self.timestamp_timer = QTimer(self)
        self.timestamp_timer.setInterval(30000)
        self.timestamp_timer.timeout.connect(
            self.refresh_timestamps
        )
        self.timestamp_timer.start()

    def refresh_timestamps(self):
        self.prune_action_channels()
        self.prune_card_motion_channels()
        if self.isVisible():
            self.viewport().update()

    def paint_scrollbar_style(self, opacity):
        dark = getattr(self.tray, "dark", True)

        color = (
            "165, 165, 173"
            if dark else
            "104, 104, 120"
        )

        alpha = round(
            160 * max(0.0, min(1.0, opacity))
        )

        style = f'''
            QScrollBar:horizontal {{
                background: transparent;
                height: 4px;
                margin: 0px;
                border: none;
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 4px;
                margin: 0px;
                border: none;
            }}

            QScrollBar::handle {{
                background: rgba({color}, {alpha});
                border-radius: 2px;
            }}

            QScrollBar::handle:horizontal {{
                min-width: 24px;
            }}

            QScrollBar::handle:vertical {{
                min-height: 24px;
            }}

            QScrollBar::add-line,
            QScrollBar::sub-line {{
                width: 0px;
                height: 0px;
                border: none;
                background: transparent;
            }}

            QScrollBar::add-page,
            QScrollBar::sub-page {{
                background: transparent;
            }}
        '''

        for bar in (
            self.horizontalScrollBar(),
            self.verticalScrollBar()
        ):
            if bar.styleSheet() != style:
                bar.setStyleSheet(style)

    def reveal_scrollbars(self, *_):
        from ui.motion import reduced_motion_enabled

        self.scrollbar_motion.set_reduced_motion(
            reduced_motion_enabled()
        )

        if self.scrollbar_motion.target != 1.0:
            self.scrollbar_motion.animate(1.0, 120)

        self.scrollbar_timer.start()

    def fade_scrollbars(self):
        from ui.motion import reduced_motion_enabled

        for bar in (
            self.horizontalScrollBar(),
            self.verticalScrollBar()
        ):
            if bar.isVisible() and (
                bar.isSliderDown() or bar.underMouse()
            ):
                self.scrollbar_timer.start()
                return

        self.scrollbar_motion.set_reduced_motion(
            reduced_motion_enabled()
        )

        self.scrollbar_motion.animate(0.0, 180)

    def wheelEvent(self, event):
        self.reveal_scrollbars()
        super().wheelEvent(event)

    def start_entry_transition(
        self, key, name, duration
    ):
        from ui.motion import MotionChannel
        from ui.motion import reduced_motion_enabled

        identity = (key, name)

        previous = self.transition_channels.pop(
            identity, None
        )

        if previous is not None:
            previous.stop()
            previous.deleteLater()

        channel = MotionChannel(self, 0.0)

        self.transition_channels[identity] = channel

        channel.changed.connect(
            lambda _: self.viewport().update()
        )

        def finish():
            if (
                self.transition_channels.get(identity)
                is channel
                and channel.value >= 1.0
            ):
                self.transition_channels.pop(identity, None)

                if name == "move":
                    self.transition_offsets.pop(key, None)

                if name == "remove":
                    self.removal_snapshots = [
                        snapshot
                        for snapshot in self.removal_snapshots
                        if snapshot[0] != key
                    ]

                channel.deleteLater()
                self.viewport().update()

        channel.settled.connect(finish)

        channel.set_reduced_motion(
            reduced_motion_enabled()
        )

        channel.animate(1.0, duration)

    def transition_value(self, key, name):
        channel = self.transition_channels.get(
            (key, name)
        )

        return channel.value if channel else 1.0

    def capture_entry_positions(self):
        return {
            self.item(i).data(Qt.ItemDataRole.UserRole):
                QRectF(self.visualItemRect(self.item(i)))
            for i in range(self.count())
        }

    def capture_removed_entry(self, item):
        from ui.motion import reduced_motion_enabled

        if reduced_motion_enabled():
            return

        if not self.isVisible():
            return

        rect = self.visualItemRect(item)

        if not self.viewport().rect().contains(rect):
            return

        key = item.data(Qt.ItemDataRole.UserRole)

        pixmap = self.viewport().grab(rect)

        self.removal_snapshots = [
            snapshot
            for snapshot in self.removal_snapshots
            if snapshot[0] != key
        ]

        self.removal_snapshots.append(
            (key, QRectF(rect), pixmap)
        )

        self.start_entry_transition(
            key, "remove", 160
        )

    def finish_entry_updates(self, before):
        from ui.motion import reduced_motion_enabled

        if reduced_motion_enabled():
            return

        if not self.isVisible():
            return

        self.doItemsLayout()

        after = self.capture_entry_positions()

        for key, rect in after.items():
            if key not in before:
                self.start_entry_transition(
                    key, "arrival", 220
                )

            else:
                delta = (
                    before[key].topLeft()
                    - rect.topLeft()
                )

                if abs(delta.x()) + abs(delta.y()) > 1:
                    self.transition_offsets[key] = delta

                    self.start_entry_transition(
                        key, "move", 180
                    )

        self.viewport().update()

    def paint_removal_snapshots(self):
        if not self.removal_snapshots:
            return

        painter = QPainter(self.viewport())

        try:
            for key, rect, pixmap in self.removal_snapshots:
                progress = self.transition_value(
                    key, "remove"
                )

                painter.setOpacity(
                    max(0.0, 1.0 - progress)
                )

                painter.drawPixmap(
                    rect.topLeft(), pixmap
                )

        finally:
            painter.end()

    def card_motion(self, key, name, target, duration):
        from ui.motion import MotionChannel
        from ui.motion import reduced_motion_enabled

        identity = (key, name)
        channel = self.card_motion_channels.get(identity)

        if channel is None:
            if target == 0.0:
                return 0.0

            channel = MotionChannel(self, 0.0)
            channel.changed.connect(
                lambda _: self.viewport().update()
            )
            self.card_motion_channels[identity] = channel

        if channel.target != target:
            channel.set_reduced_motion(
                reduced_motion_enabled()
            )
            channel.animate(target, duration)

        return channel.value

    def release_card_motion(self):
        self.pressed_card_key = None
        self.pressed_action_key = None
        self.viewport().update()

    def reset_pointer_state(self):
        self.hovered_card_key = None
        self._pressed_card_action = None
        self._pressed_clear_search = False
        self.release_card_motion()

    def leaveEvent(self, event):
        self.reset_pointer_state()
        super().leaveEvent(event)

    def hideEvent(self, event):
        self.reset_pointer_state()
        super().hideEvent(event)

    def focusOutEvent(self, event):
        self.keyboard_navigation = False
        self.reset_pointer_state()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        self.keyboard_navigation = True
        self.viewport().update()
        super().keyPressEvent(event)

    def mouseMoveEvent(self, event):
        item = self.itemAt(event.position().toPoint())

        key = (
            item.data(Qt.ItemDataRole.UserRole)
            if item is not None else None
        )

        if key != self.hovered_card_key:
            self.hovered_card_key = key
            self.viewport().update()

        super().mouseMoveEvent(event)

    def action_visibility(self, key, visible):
        from ui.motion import MotionChannel
        from ui.motion import reduced_motion_enabled

        channel = self.action_channels.get(key)

        if channel is None:
            if not visible:
                return 0.0

            channel = MotionChannel(self, 0.0)
            channel.changed.connect(
                lambda _: self.viewport().update()
            )
            self.action_channels[key] = channel

        target = 1.0 if visible else 0.0

        if channel.target != target:
            channel.set_reduced_motion(
                reduced_motion_enabled()
            )
            channel.animate(
                target,
                120 if visible else 100
            )

        return channel.value

    def prune_action_channels(self):
        keys = {
            self.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.count())
        }

        for key in list(self.action_channels):
            if key not in keys:
                channel = self.action_channels.pop(key)
                channel.stop()
                channel.deleteLater()

    def prune_card_motion_channels(self):
        keys = {
            self.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.count())
        }

        for identity in list(self.card_motion_channels):
            if identity[0] not in keys:
                channel = self.card_motion_channels.pop(
                    identity
                )
                channel.stop()
                channel.deleteLater()

    def show_copied_feedback(self, key):
        from ui.motion import reduced_motion_enabled

        self.copied_timer.stop()
        self.copied_motion.stop()
        self.copied_key = key

        self.copied_motion.set_reduced_motion(
            reduced_motion_enabled()
        )

        self.copied_motion.jump(0.0)
        self.copied_motion.animate(1.0, 180)
        self.viewport().update()

    def finish_copied_motion(self):
        if self.copied_motion.value >= 1.0:
            self.copied_timer.start(1000)

        elif self.copied_motion.value <= 0.0:
            if self.copied_motion.target == 0.0:
                self.viewport().update()

    def hide_copied_feedback(self):
        self.copied_motion.animate(0.0, 160)

    def animated_action_rects(self, item):
        from PySide6.QtGui import QTransform

        key = item.data(Qt.ItemDataRole.UserRole)
        rect = QRectF(self.visualItemRect(item))
        center = rect.center()

        def motion_value(name):
            channel = self.card_motion_channels.get(
                (key, name)
            )
            return channel.value if channel else 0.0

        lift = motion_value("lift")
        press = motion_value("press")
        arrival = self.transition_value(key, "arrival")
        movement = self.transition_value(key, "move")
        offset = self.transition_offsets.get(key)

        transform = QTransform()

        if offset is not None:
            transform.translate(
                offset.x() * (1.0 - movement),
                offset.y() * (1.0 - movement)
            )

        transform.translate(
            center.x(),
            center.y() - 3.0 * lift
            + 7.0 * (1.0 - arrival)
        )

        scale = (
            (1.0 - 0.03 * press)
            * (0.94 + 0.06 * arrival)
        )

        transform.scale(scale, scale)
        transform.translate(-center.x(), -center.y())

        return {
            name: transform.mapRect(target)
            for name, target in card_action_rects(rect).items()
        }

    def mousePressEvent(self, event):
        self.keyboard_navigation = False
        self.release_card_motion()
        self._pressed_card_action = None

        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            item = self.itemAt(pos)

            if item is not None:
                key = item.data(Qt.ItemDataRole.UserRole)
                channel = self.action_channels.get(key)

                actions = (
                    self.animated_action_rects(item)
                    if channel is not None
                    and channel.value > 0.1
                    else {}
                )

                for name, rect in actions.items():
                    if rect.contains(event.position()):
                        self._pressed_card_action = (
                            item.data(Qt.ItemDataRole.UserRole),
                            name
                        )
                        self.pressed_action_key = (
                            item.data(Qt.ItemDataRole.UserRole),
                            name
                        )

                        self.viewport().update()
                        event.accept()
                        return

                self.pressed_card_key = item.data(
                    Qt.ItemDataRole.UserRole
                )
                self.viewport().update()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.release_card_motion()
        pressed = getattr(
            self, "_pressed_card_action", None
        )

        self._pressed_card_action = None

        if pressed is not None:
            key, name = pressed
            item = self.itemAt(event.position().toPoint())

            if item is not None:
                current_key = item.data(
                    Qt.ItemDataRole.UserRole
                )

                target = self.animated_action_rects(
                    item
                ).get(name)

                if (
                    event.button() == Qt.MouseButton.LeftButton
                    and current_key == key
                    and target is not None
                    and target.contains(event.position())
                ):
                    if name == "copy":
                        self.tray.restore_clipboard_item(item)
                    elif name == "remove":
                        self.tray.clipboard_history.delete_entry(key)

            event.accept()
            return

        super().mouseReleaseEvent(event)

    def set_empty_state(self, state):
        from ui.motion import reduced_motion_enabled

        if state == self.pending_empty_state:
            return

        self.pending_empty_state = state

        self.empty_motion.set_reduced_motion(
            reduced_motion_enabled()
        )

        if self.empty_state is None:
            self.finish_empty_transition()

        elif state != self.empty_state:
            self.empty_motion.animate(0.0, 140)

        else:
            self.empty_motion.animate(1.0, 180)

    def finish_empty_transition(self):
        if self.empty_motion.value > 0.0:
            return

        self.empty_state = self.pending_empty_state
        self.empty_clear_rect = QRectF()

        if self.empty_state is not None:
            self.empty_motion.animate(1.0, 180)

        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)

        self.paint_removal_snapshots()

        state = self.empty_state
        opacity = self.empty_motion.value

        self.empty_clear_rect = QRectF()

        if state is None or opacity <= 0:
            return

        from PySide6.QtGui import QPainter, QColor, QFont

        states = {
            "empty": (
                "clipboard",
                "Your clipboard is empty",
                "Copy something to get started"
            ),
            "search": (
                "search",
                "No matching entries",
                "Try a different search"
            ),
            "paused": (
                "pause",
                "Your clipboard is empty",
                "Resume monitoring to capture entries"
            )
        }

        icon_name, heading, subtitle = states[state]

        area = QRectF(self.viewport().rect())
        width = area.width()
        height = area.height()

        if width < 40 or height < 20:
            return

        dark = self.tray.dark

        foreground = QColor(
            "#f5f5fa" if dark else "#22222b"
        )
        muted = QColor(
            "#a5a5ad" if dark else "#686878"
        )
        accent = QColor(
            "#9980f6" if dark else "#5842e1"
        )

        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QFontMetrics, QPen

        if state == "paused":
            heading = "Clipboard monitoring paused"

        # Responsive dimensions.
        scale = max(
            0.6,
            min(1.0, width / 340, height / 70)
        )

        icon_size = round(30 * scale)
        divider_height = max(22, round(34 * scale))
        gap = max(6, round(12 * scale))

        primary_size = max(10, round(12 * scale))
        secondary_size = max(9, round(10 * scale))

        primary = QFont(Typography.FAMILY)
        primary.setPixelSize(primary_size)
        primary.setWeight(QFont.Weight.Medium)

        secondary = QFont(Typography.FAMILY)
        secondary.setPixelSize(secondary_size)

        primary_metrics = QFontMetrics(primary)
        secondary_metrics = QFontMetrics(secondary)

        heading_height = primary_metrics.height() + 2
        subtitle_height = secondary_metrics.height() + 2
        clear_height = secondary_metrics.height() + 6

        show_icon = width >= 110 and height >= 28

        show_subtitle = height >= (
            heading_height + subtitle_height + 6
        )

        show_clear = (
            state == "search"
            and height >= (
                heading_height
                + subtitle_height
                + clear_height
                + 6
            )
        )

        # Stable alignment across all three states.
        headings = [
            "Your clipboard is empty",
            "No matching entries",
            "Clipboard monitoring paused"
        ]

        subtitles = [
            "Copy something to get started",
            "Try a different search",
            "Resume monitoring to capture entries"
        ]

        desired_text_width = max(
            max(
                primary_metrics.horizontalAdvance(t)
                for t in headings
            ),
            max(
                secondary_metrics.horizontalAdvance(t)
                for t in subtitles
            )
        ) + 8

        icon_width = (
            icon_size + gap * 2 + 1
            if show_icon else 0
        )

        group_width = min(
            width - 16,
            icon_width + desired_text_width
        )

        text_width = max(
            1, group_width - icon_width
        )

        x = (width - group_width) / 2

        center_y = (
            height / 2 + 3.0 * (1.0 - opacity)
        )

        painter = QPainter(self.viewport())

        try:
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            painter.setOpacity(opacity)

            if show_icon:
                icon_rect = QRectF(
                    x,
                    center_y - icon_size / 2,
                    icon_size,
                    icon_size
                )

                if state == "empty":
                    # Dedicated clipboard glyph.
                    # Avoid the unsupported icon fallback.
                    painter.save()

                    painter.translate(icon_rect.topLeft())
                    painter.scale(
                        icon_size / 24,
                        icon_size / 24
                    )

                    pen = QPen(muted)
                    pen.setWidthF(1.6)
                    pen.setCapStyle(
                        Qt.PenCapStyle.RoundCap
                    )
                    pen.setJoinStyle(
                        Qt.PenJoinStyle.RoundJoin
                    )

                    painter.setPen(pen)
                    painter.setBrush(
                        Qt.BrushStyle.NoBrush
                    )

                    painter.drawRoundedRect(
                        QRectF(5, 5, 14, 17),
                        2, 2
                    )

                    painter.drawRoundedRect(
                        QRectF(9, 2, 6, 5),
                        1.5, 1.5
                    )

                    painter.drawLine(
                        QPointF(9, 12),
                        QPointF(15, 12)
                    )

                    painter.drawLine(
                        QPointF(9, 16),
                        QPointF(15, 16)
                    )

                    painter.restore()

                else:
                    toolbar_icon(
                        icon_name, muted.name()
                    ).paint(
                        painter,
                        icon_rect.toAlignedRect()
                    )

                x += icon_size + gap

                divider_color = QColor(
                    "#505156" if dark else "#c7c9cf"
                )

                painter.fillRect(
                    QRectF(
                        x,
                        center_y - divider_height / 2,
                        1,
                        divider_height
                    ),
                    divider_color
                )

                x += 1 + gap

            text_height = heading_height

            if show_subtitle:
                text_height += subtitle_height

            if show_clear:
                text_height += clear_height

            y = center_y - text_height / 2

            alignment = (
                Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignVCenter
            )

            painter.setFont(primary)
            painter.setPen(foreground)

            painter.drawText(
                QRectF(
                    x, y,
                    text_width,
                    heading_height
                ),
                alignment,
                primary_metrics.elidedText(
                    heading,
                    Qt.TextElideMode.ElideRight,
                    int(text_width)
                )
            )

            y += heading_height

            painter.setFont(secondary)

            if show_subtitle:
                painter.setPen(muted)

                painter.drawText(
                    QRectF(
                        x, y,
                        text_width,
                        subtitle_height
                    ),
                    alignment,
                    secondary_metrics.elidedText(
                        subtitle,
                        Qt.TextElideMode.ElideRight,
                        int(text_width)
                    )
                )

                y += subtitle_height

            if show_clear:
                painter.setPen(accent)

                self.empty_clear_rect = QRectF(
                    x, y,
                    min(100, text_width),
                    clear_height
                )

                painter.drawText(
                    self.empty_clear_rect,
                    alignment,
                    "Clear search"
                )

        finally:
            painter.end()

    def eventFilter(self, watched, event):
        if watched is self.viewport() and hasattr(
            self, "hovered_card_key"
        ):
            if event.type() in (
                QEvent.Type.Leave,
                QEvent.Type.Hide,
                QEvent.Type.UngrabMouse
            ):
                self.reset_pointer_state()

        if hasattr(self, "scrollbar_motion"):
            if watched in (
                self.horizontalScrollBar(),
                self.verticalScrollBar()
            ):
                if event.type() in (
                    QEvent.Type.Enter,
                    QEvent.Type.MouseButtonPress
                ):
                    self.reveal_scrollbars()

                elif event.type() == QEvent.Type.Leave:
                    self.scrollbar_timer.start()

        if watched is self.viewport():
            if event.type() == QEvent.Type.MouseButtonPress:
                self._pressed_clear_search = (
                    self.empty_state == "search"
                    and self.pending_empty_state == "search"
                    and self.count() == 0
                    and event.button() == Qt.MouseButton.LeftButton
                    and self.empty_clear_rect.contains(
                        event.position()
                    )
                )

                if self._pressed_clear_search:
                    return True

            elif event.type() == QEvent.Type.MouseButtonRelease:
                pressed = self._pressed_clear_search
                self._pressed_clear_search = False

                if pressed:
                    if (
                        self.empty_state == "search"
                        and self.pending_empty_state == "search"
                        and self.count() == 0
                        and event.button() == Qt.MouseButton.LeftButton
                        and self.empty_clear_rect.contains(
                            event.position()
                        )
                    ):
                        self.tray.clipboard_search.clear()
                        self.tray.clipboard_search.setFocus()

                    return True

        if (
            watched is self.viewport()
            and event.type() == QEvent.Type.Resize
            and hasattr(self, "layout_timer")
        ):
            self.layout_timer.start(0)

        return super().eventFilter(watched, event)

    def showEvent(self, event):
        super().showEvent(event)
        self.layout_timer.start(0)

    def refresh_layout(self):
        gap = Spacing.CONTENT
        target_height = Geometry.CLIPBOARD_HEIGHT

        available = self.maximumViewportSize().height()

        expanded = available >= (
            2 * (target_height + gap)
        )

        horizontal = (
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            if expanded
            else Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        vertical = (
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
            if expanded
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        changed = False

        if self.isWrapping() != expanded:
            self.setWrapping(expanded)
            changed = True

        if self.horizontalScrollBarPolicy() != horizontal:
            self.setHorizontalScrollBarPolicy(horizontal)
            changed = True

        if self.verticalScrollBarPolicy() != vertical:
            self.setVerticalScrollBarPolicy(vertical)
            changed = True

        height = (
            target_height if expanded
            else max(1, min(
                target_height,
                self.viewport().height() - gap
            ))
        )

        size = QSize(
            Geometry.CLIPBOARD_WIDTH,
            height
        )

        if self.card_size != size:
            self.card_size = size
            changed = True

        if changed:
            self.doItemsLayout()

        self.viewport().update()
