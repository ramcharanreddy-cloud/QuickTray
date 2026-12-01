import os
from functools import lru_cache

from PySide6.QtCore import (
    QEvent,
    QMimeData,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QColor, QDrag, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QListWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from core.security import safe_file
from ui.animations import Motion


@lru_cache(maxsize=512)
def file_metadata(path):
    try:
        if os.path.isdir(path):
            return "Folder"

        size = os.path.getsize(path)

        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                if unit == "B":
                    return f"{int(size)} B"
                return f"{size:.1f} {unit}"
            size /= 1024

    except (OSError, TypeError):
        return ""

    return ""


class CardDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return self.parent().gridSize()
    def paint(self,painter,option,index):
        opt=QStyleOptionViewItem(option); self.initStyleOption(opt,index)
        painter.save(); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=QRectF(opt.rect).adjusted(2,3,-2,-3); selected=bool(opt.state & QStyle.StateFlag.State_Selected); hover=bool(opt.state & QStyle.StateFlag.State_MouseOver)
        view=self.parent(); dark=view.window().dark
        path=index.data(Qt.ItemDataRole.UserRole); strength=view.motion.hover.get(path,0)
        progress=view.motion.progress(path); painter.setOpacity(.85+.15*progress); painter.translate(0,2*(1-progress))
        if selected or hover:
            bg=('#48494d' if selected else '#37383c') if dark else ('#d4dce8' if selected else '#e5e7eb')
            painter.setBrush(QColor(bg)); painter.setPen(Qt.PenStyle.NoPen); painter.drawRoundedRect(r,7,7)
        if selected:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(
                QColor("#9980f6" if dark else "#5842e1"), 0.8
            ))
            painter.drawRoundedRect(r, 7, 7)
        from ui.menus import is_image

        role = int(Qt.ItemDataRole.UserRole)
        stack_count = index.data(role + 20)
        image = is_image(path)

        amount = max(
            0.0, min(1.0, float(strength))
        )

        if view.dragging or view.drop_active:
            amount = 0.0

        pressed = (
            image
            and getattr(view, "_pressed_image", None) == path
            and not view.dragging
        )

        painter.save()
        painter.setClipRect(r)
        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        def photo(icon, cx, cy, width, height,
                  angle=0, frame=False):
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(angle)

            width = max(1, width * image_scale)
            height = max(1, height * image_scale)

            pix = icon.pixmap(
                QSize(int(width), int(height))
            )

            actual = pix.deviceIndependentSize()
            target = QRectF(
                -actual.width()/2,
                -actual.height()/2,
                actual.width(),
                actual.height()
            )

            if frame:
                painter.setPen(
                    QPen(QColor("#85878c"), 0.8)
                )
                painter.setBrush(QColor(
                    "#42444a" if dark else "#e1e3e7"
                ))
                painter.drawRoundedRect(
                    QRectF(
                        -width/2, -height/2,
                        width, height
                    ),
                    3, 3
                )

            painter.drawPixmap(
                target, pix, QRectF(pix.rect())
            )
            painter.restore()

        cx = r.center().x()
        show_metadata = r.height() >= 86
        show_label = r.height() >= 24

        label_space = (
            34 if show_metadata
            else 19 if show_label
            else 0
        )

        image_height = max(
            1, min(56, r.height() - label_space - 6)
        )
        image_scale = image_height / 56
        cy = r.top() + 3 + image_height / 2

        scale = (
            0.94 if pressed
            else 1 + 0.04*amount
        )

        if stack_count:
            back_icons = index.data(role + 21) or []

            for number, icon in enumerate(back_icons):
                direction = -1 if number == 0 else 1

                photo(
                    icon,
                    cx + direction * (5 + 6*amount),
                    cy - 4 - 2*amount,
                    54, 36,
                    direction * (12 + 7*amount),
                    True
                )

            photo(
                opt.icon,
                cx, cy - 3*amount,
                62*scale, 40*scale,
                frame=True
            )

            # Adaptive stack counter
            if image_height >= 16 and r.width() >= 26:
                from ui.design import Geometry

                count_text = (
                    str(stack_count)
                    if stack_count < 100
                    else "99+"
                )

                badge_height = min(
                    17.0, max(12.0, image_height * 0.30)
                )

                font = painter.font()
                font.setPixelSize(
                    max(8, min(10, int(badge_height * 0.65)))
                )
                font.setBold(True)
                painter.setFont(font)

                badge_width = max(
                    badge_height,
                    painter.fontMetrics().horizontalAdvance(
                        count_text
                    ) + 10
                )

                badge_width = min(
                    badge_width, r.width() - 4
                )

                badge = QRectF(
                    min(
                        cx + 10 * image_scale,
                        r.right() - badge_width - 2
                    ),
                    max(
                        r.top() + 1,
                        cy + image_height / 2
                        - badge_height - 1
                    ),
                    badge_width,
                    badge_height
                )

                background = QColor(
                    "#18191c" if dark else "#34363b"
                )
                background.setAlpha(
                    int(225 + 30 * amount)
                )

                radius = min(
                    Geometry.COUNTER_RADIUS,
                    badge_height / 2
                )

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(background)
                painter.drawRoundedRect(
                    badge, radius, radius
                )

                painter.setPen(QColor("#ffffff"))
                painter.drawText(
                    badge,
                    Qt.AlignmentFlag.AlignCenter,
                    count_text
                )

        elif image:
            photo(
                opt.icon,
                cx, cy - 3*amount,
                max(1, min(72, r.width()-8))*scale, 56*scale
            )

        else:
            photo(
                opt.icon,
                cx, cy,
                max(1, min(72, r.width()-8)), 56
            )

        painter.restore()

        if not show_label:
            painter.restore()
            return

        from PySide6.QtGui import QFont, QFontMetrics

        font = QFont("Segoe UI")
        font.setPixelSize(11)
        painter.setFont(font)

        label_width = max(1, int(r.width() - 8))

        text = QFontMetrics(font).elidedText(
            opt.text,
            Qt.TextElideMode.ElideMiddle,
            label_width
        )

        painter.setPen(QColor(
            "#f5f5fa" if dark else "#22222b"
        ))

        painter.drawText(
            QRectF(
                r.left()+4,
                r.bottom()-(31 if show_metadata else 17),
                label_width, 16
            ),
            Qt.AlignmentFlag.AlignCenter,
            text
        )

        if not show_metadata:
            painter.restore()
            return

        font.setPixelSize(10)
        painter.setFont(font)

        painter.setPen(QColor(
            "#a5a5ad" if dark else "#686878"
        ))

        metadata = (
            f"{stack_count} images"
            if stack_count
            else file_metadata(path)
        )

        painter.drawText(
            QRectF(
                r.left()+4, r.bottom()-15,
                label_width, 13
            ),
            Qt.AlignmentFlag.AlignCenter,
            QFontMetrics(font).elidedText(
                metadata,
                Qt.TextElideMode.ElideRight,
                label_width
            )
        )

        painter.restore()



class DragHandle(QLabel):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.offset = (
                event.globalPosition().toPoint()
                - self.window().pos()
            )
            event.accept()

    def mouseMoveEvent(self, event):
        from PySide6.QtWidgets import QApplication

        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and getattr(self, "offset", None) is not None
        ):
            tray = self.window()
            cursor = event.globalPosition().toPoint()

            screen = (
                QApplication.screenAt(cursor)
                or tray.screen()
                or QApplication.primaryScreen()
            )

            area = screen.availableGeometry()
            target = cursor - self.offset

            max_x = max(
                area.left(),
                area.right() - tray.width() + 1
            )

            max_y = max(
                area.top(),
                area.bottom() - tray.height() + 1
            )

            x = max(
                area.left(),
                min(target.x(), max_x)
            )

            y = max(
                area.top(),
                min(target.y(), max_y)
            )

            tray.move(x, y)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.offset = None
        event.accept()


class Files(QListWidget):
    dropped = Signal()
    files_received = Signal(list)
    dragging = False
    def __init__(self, parent=None):
        super().__init__(parent)
        self.motion=Motion(self)
        self.drop_active = False

        self.setAccessibleName("Recent files")
        self.layout_timer = QTimer(self)
        self.layout_timer.setSingleShot(True)
        self.layout_timer.timeout.connect(self.fit_grid)
        self.viewport().installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched is self.viewport() and event.type() == QEvent.Type.Resize:
            self.layout_timer.start(0)
        return super().eventFilter(watched, event)

    def fit_grid(self):
        if self.dragging or getattr(
            self, "_stack_animating", False
        ):
            self.layout_timer.start(100)
            return

        from PySide6.QtWidgets import QListView

        w = self.viewport().width()
        h = self.viewport().height()

        if w < 1 or h < 1:
            return

        compact = self.maximumViewportSize().height() < 200

        horizontal = (
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
            if compact
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        vertical = (
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            if compact
            else Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        changed = False

        if self.flow() != QListView.Flow.LeftToRight:
            self.setFlow(QListView.Flow.LeftToRight)
            changed = True

        if self.isWrapping() != (not compact):
            self.setWrapping(not compact)
            changed = True

        if self.horizontalScrollBarPolicy() != horizontal:
            self.setHorizontalScrollBarPolicy(horizontal)
            changed = True

        if self.verticalScrollBarPolicy() != vertical:
            self.setVerticalScrollBarPolicy(vertical)
            changed = True

        available_width = (
            self.maximumViewportSize().width()
        )

        if not compact:
            available_width -= 4

        available_width = max(1, available_width)

        columns = max(1, available_width // 96)
        cell_width = max(1, available_width // columns)

        cell_height = (
            max(1, min(100, h - 2))
            if compact else 100
        )

        size = QSize(cell_width, cell_height)

        if self.gridSize() != size:
            self.setGridSize(size)
            changed = True

        if changed:
            self.doItemsLayout()
            self.viewport().update()

    def mousePressEvent(self, event):
        if getattr(self, "_stack_animating", False):
            event.accept()
            return
        from ui.menus import is_image

        item = self.itemAt(event.position().toPoint())
        self._pressed_image = None

        if (
            event.button() == Qt.MouseButton.LeftButton
            and item is not None
        ):
            path = item.data(Qt.ItemDataRole.UserRole)
            if is_image(path):
                self._pressed_image = path
                self.viewport().update()

        if (
            event.button() == Qt.MouseButton.LeftButton
            and item is not None
            and item.data(int(Qt.ItemDataRole.UserRole) + 20)
        ):
            self.press_pos = None
            self._stack_pressed = True
            event.accept()
            return

        self._stack_pressed = False
        super().mousePressEvent(event)
        self.press_pos = event.position().toPoint() if event.button() == Qt.MouseButton.LeftButton and self.itemAt(event.position().toPoint()) else None

    def mouseMoveEvent(self, event):
        if getattr(self, "_stack_animating", False):
            event.accept()
            return
        item=self.itemAt(event.position().toPoint()); self.motion.point(item.data(Qt.ItemDataRole.UserRole) if item else None)
        pos = getattr(self, 'press_pos', None)
        if pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            if (event.position().toPoint() - pos).manhattanLength() >= QApplication.startDragDistance():
                self.press_pos = None
                self.startDrag(Qt.DropAction.CopyAction)
                self.setState(QListWidget.State.NoState)
                return
        super().mouseMoveEvent(event)

    def leaveEvent(self,event):
        self._pressed_image = None
        self.motion.point(None)
        self.viewport().update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if getattr(self, "_stack_animating", False):
            event.accept()
            return
        self._pressed_image = None
        self.viewport().update()
        self.press_pos = None

        if getattr(self, "_stack_pressed", False):
            self._stack_pressed = False
            item = self.itemAt(event.position().toPoint())

            if (
                item is not None
                and item.data(int(Qt.ItemDataRole.UserRole) + 20)
            ):
                from ui.menus import show_stack
                show_stack(self.window())

            event.accept()
            return

        super().mouseReleaseEvent(event)



    def visible_selection(self):
        return [
            item for item in self.selectedItems()
            if not item.isHidden()
            and not item.data(int(Qt.ItemDataRole.UserRole) + 20)
        ]

    def copy_selected(self):
        paths = [
            item.data(Qt.ItemDataRole.UserRole)
            for item in self.visible_selection()
        ]
        urls = [
            QUrl.fromLocalFile(path)
            for path in paths if safe_file(path)
        ]
        if urls:
            mime = QMimeData()
            mime.setUrls(urls)
            QApplication.clipboard().setMimeData(mime)

    def keyPressEvent(self, event):
        if getattr(self, "_stack_animating", False):
            event.accept()
            return
        key = event.key()
        modifiers = event.modifiers()

        if modifiers == Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_A:
                self.clearSelection()
                for row in range(self.count()):
                    item = self.item(row)
                    if (
                        not item.isHidden()
                        and not item.data(
                            int(Qt.ItemDataRole.UserRole) + 20
                        )
                    ):
                        item.setSelected(True)
                event.accept()
                return

            if key == Qt.Key.Key_C:
                self.copy_selected()
                event.accept()
                return

        if key == Qt.Key.Key_Escape:
            self.clearSelection()
            event.accept()
            return

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            selected = self.visible_selection()
            if len(selected) == 1:
                self.window().open_file(selected[0])
            event.accept()
            return

        super().keyPressEvent(event)

    def set_drop_feedback(self, active):
        if self.drop_active == active:
            return

        self.drop_active = active
        self.viewport().update()
        self.viewport().repaint()

    def dragLeaveEvent(self, event):
        self.set_drop_feedback(False)
        super().dragLeaveEvent(event)

    def paintEvent(self, event):
        if getattr(self, "_stack_transition_paint", False):
            return

        if not self.drop_active:
            super().paintEvent(event)

        empty = not any(
            not self.item(row).isHidden()
            for row in range(self.count())
        )

        if not empty and not self.drop_active:
            return

        painter = QPainter(self.viewport())
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        dark = getattr(self.window(), "dark", True)
        rect = QRectF(self.viewport().rect())

        if self.drop_active:
            bg = "#30343a" if dark else "#e2e7ed"
            fg = "#f1f1f7" if dark else "#292932"
            muted = "#a5a5ad" if dark else "#62666c"
            border = "#91a9c7" if dark else "#788da6"

            painter.setBrush(QColor(bg))
            painter.setPen(QPen(
                QColor(border),
                1.5,
                Qt.PenStyle.DashLine
            ))

            painter.drawRoundedRect(
                rect.adjusted(3, 3, -3, -3),
                6, 6
            )

            cx = rect.center().x()
            cy = rect.center().y()

            # Compact file icon.
            if rect.height() >= 65:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor(fg), 1.5))

                painter.drawRoundedRect(
                    QRectF(cx-8, cy-30, 16, 20),
                    2, 2
                )

                painter.drawLine(
                    QPointF(cx, cy-25),
                    QPointF(cx, cy-15)
                )
                painter.drawLine(
                    QPointF(cx-4, cy-19),
                    QPointF(cx, cy-15)
                )
                painter.drawLine(
                    QPointF(cx+4, cy-19),
                    QPointF(cx, cy-15)
                )

            font = painter.font()
            font.setPixelSize(13)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(fg))

            painter.drawText(
                QRectF(0, cy-7, rect.width(), 22),
                Qt.AlignmentFlag.AlignCenter,
                "Drop files here"
            )

            if rect.height() >= 65:
                font.setPixelSize(11)
                font.setBold(False)
                painter.setFont(font)
                painter.setPen(QColor(muted))

                painter.drawText(
                    QRectF(0, cy+15, rect.width(), 16),
                    Qt.AlignmentFlag.AlignCenter,
                    "Add to QuickTray"
                )

        elif empty:
            painter.setPen(QColor(
                "#a5a5ad" if dark else "#686878"
            ))

            painter.drawText(
                rect.adjusted(8, 4, -8, -4),
                Qt.AlignmentFlag.AlignCenter,
                "No files to display\nDrop files here or browse"
            )

        painter.end()

    def dragEnterEvent(self, event):
        accepted = event.source() is not self and any(
            url.isLocalFile()
            for url in event.mimeData().urls()
        )
        self.set_drop_feedback(accepted)
        if accepted:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        accepted = event.source() is not self and any(
            url.isLocalFile()
            for url in event.mimeData().urls()
        )
        self.set_drop_feedback(accepted)
        if accepted:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        self.set_drop_feedback(False)
        if event.source() is self:
            event.ignore()
            return

        paths = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if safe_file(path):
                    paths.append(path)

        if paths:
            self.files_received.emit(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def startDrag(self, actions):
        if self.dragging: return
        self._pressed_image = None
        self.motion.point(None)
        self.viewport().update()
        paths=[QUrl.fromLocalFile(i.data(Qt.ItemDataRole.UserRole)) for i in self.visible_selection() if safe_file(i.data(Qt.ItemDataRole.UserRole))]
        if paths:
            mime=QMimeData(); mime.setUrls(paths)
            drag=QDrag(self); drag.setMimeData(mime)
            item = self.currentItem()
            if item: drag.setPixmap(item.icon().pixmap(68,54))
            self.dragging = True
            try:
                result = drag.exec(Qt.DropAction.CopyAction, Qt.DropAction.CopyAction)
            finally:
                self.dragging = False
            if result != Qt.DropAction.IgnoreAction: self.dropped.emit()
