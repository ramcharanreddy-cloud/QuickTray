from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QPalette, QRegion
from PySide6.QtWidgets import (QApplication, QDialog, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QScrollArea, QGraphicsOpacityEffect, QMessageBox, QStylePainter, QStyleOptionButton, QStyle)
from ui.design import palette, Timing, Easing
from ui.motion import MotionChannel, reduced_motion_enabled


class SemanticIcon(QWidget):
    def __init__(self, kind, color, surface, parent=None):
        super().__init__(parent)
        self.kind, self.color, self.surface = kind, QColor(color), QColor(surface)
        self.setFixedSize(40, 40)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        tint = QColor(self.color)
        tint.setAlphaF(.12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tint)
        p.drawRoundedRect(QRectF(0, 0, 40, 40), 11, 11)
        p.setBrush(self.color)
        p.drawEllipse(QRectF(8.5, 8.5, 23, 23))
        p.setPen(self.surface)
        font = p.font()
        font.setPixelSize(17)
        font.setBold(True)
        p.setFont(font)
        glyph = {QMessageBox.Icon.Question: '?', QMessageBox.Icon.Information: 'i',
                 QMessageBox.Icon.Warning: '!', QMessageBox.Icon.Critical: '×'}.get(self.kind, 'i')
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, glyph)


class GlareButton(QPushButton):
    def __init__(self, text, reduced, parent=None):
        super().__init__(text, parent)
        self.glare = MotionChannel(self, 0)
        self.glare.set_reduced_motion(reduced)
        self.glare.changed.connect(lambda _: self.update())
        self.reduced = reduced
        self.press_motion = MotionChannel(self, 1.0)
        self.press_motion.set_reduced_motion(reduced)
        self.press_motion.changed.connect(lambda _: self.update())
        self.pressed.connect(lambda: self.press_motion.animate(0.97, Timing.PRESS))
        self.released.connect(lambda: self.press_motion.animate(1.0, Timing.RELEASE))
        self.setMinimumSize(72, 32)
        self.setFixedHeight(32)

    def enterEvent(self, event):
        super().enterEvent(event)
        if not self.reduced:
            self.glare.jump(0)
            self.glare.animate(1, 450)

    def leaveEvent(self, event):
        self.glare.jump(1)
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QStylePainter(self)
        p.translate(self.width()/2, self.height()/2)
        p.scale(self.press_motion.value, self.press_motion.value)
        p.translate(-self.width()/2, -self.height()/2)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        p.drawControl(QStyle.ControlElement.CE_PushButton, option)
        if not self.glare.running:
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x = (self.width() + 60) * self.glare.value - 30
        gradient = QLinearGradient(x-24, 0, x+24, self.height())
        gradient.setColorAt(0, QColor(255,255,255,0))
        gradient.setColorAt(.5, QColor(255,255,255,45))
        gradient.setColorAt(1, QColor(255,255,255,0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(gradient)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1), 7, 7)


class SoftSurfaceDialog(QDialog):
    def __init__(self, parent, title, text, kind, buttons, default):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowIcon(parent.windowIcon() if parent else QApplication.windowIcon())
        owner = parent
        while owner is not None and not hasattr(owner, 'theme'):
            owner = owner.parentWidget()
        theme = getattr(owner, 'theme', 'system')
        dark = theme == 'dark' or (theme == 'system' and QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128)
        p = palette(dark)
        accent = '#9980f6' if dark else '#5842e1'
        border = '#414247' if dark else '#d6d6df'
        footer = '#292a2e' if dark else '#f0f0f3'
        color = {QMessageBox.Icon.Warning: '#b58a40', QMessageBox.Icon.Critical: '#d85c65'}.get(kind, accent)
        self.reduced = reduced_motion_enabled()
        self.cancel_code = QMessageBox.StandardButton.No if buttons & QMessageBox.StandardButton.No else QMessageBox.StandardButton.Ok
        self.closing = False
        self.setObjectName('softMessage')
        self.setStyleSheet(f"""QDialog#softMessage {{background:{p.surface}; color:{p.foreground};}}
        QLabel {{background:transparent;color:{p.foreground};font-family:'Segoe UI';font-size:12px;}}
        QLabel#messageHeading {{font-size:14px;font-weight:600;}}
        QLabel#messageText {{color:{p.muted};}}
        QWidget#messageFooter {{background:{footer};border-top:1px solid {border};}}
        QPushButton {{background:{p.surface};color:{p.foreground};border:1px solid {border};border-radius:7px;font-family:'Segoe UI';font-size:12px;font-weight:500;}}
        QPushButton:hover {{background:{p.hover};}}
        QPushButton:pressed {{background:{p.selected};}}
        QPushButton:default, QPushButton:focus {{border:1px solid {accent};}}
        QScrollArea {{border:0;background:transparent;}}""")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        header = QWidget(self)
        header.setFixedHeight(36)
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(12, 0, 6, 0)
        brand = QLabel(header)
        brand.setPixmap(self.windowIcon().pixmap(16, 16))
        header_row.addWidget(brand)
        header_row.addWidget(QLabel("QuickTray", header), 1)
        close = QPushButton("\u00d7", header)
        close.setFixedSize(28, 26)
        close.setAccessibleName("Close dialog")
        close.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        header_row.addWidget(close)
        layout.addWidget(header)
        body = QWidget(self)
        row = QHBoxLayout(body)
        row.setContentsMargins(16,16,16,16)
        row.setSpacing(12)
        row.addWidget(SemanticIcon(kind,color,p.surface,body),0,Qt.AlignmentFlag.AlignTop)
        copy = QVBoxLayout()
        copy.setSpacing(6)
        heading = QLabel(title,body)
        heading.setObjectName('messageHeading')
        heading.setTextFormat(Qt.TextFormat.PlainText)
        heading.setWordWrap(True)
        copy.addWidget(heading)
        label = QLabel(text,body)
        label.setObjectName('messageText')
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        copy.addWidget(label)
        row.addLayout(copy,1)
        screen = parent.screen() if parent else QApplication.primaryScreen()
        area = screen.availableGeometry()
        width = min(360, max(1, area.width()-32))
        body.setMinimumWidth(0)
        body.adjustSize()
        scroll = QScrollArea(self)
        scroll.setWidget(body)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedHeight(min(max(104,body.heightForWidth(width-2),body.sizeHint().height()),max(48,area.height()-140)))
        layout.addWidget(scroll)
        foot = QWidget(self)
        foot.setObjectName('messageFooter')
        actions = QHBoxLayout(foot)
        actions.setContentsMargins(16,12,16,12)
        actions.setSpacing(8)
        actions.addStretch()
        for code, name in [(QMessageBox.StandardButton.Yes,'Yes'),(QMessageBox.StandardButton.No,'No'),(QMessageBox.StandardButton.Ok,'OK')]:
            if buttons & code:
                button = GlareButton(name,self.reduced,foot)
                button.setAutoDefault(True)
                button.clicked.connect(lambda checked=False,c=code: self.finish(c))
                actions.addWidget(button)
                if code == default:
                    button.setDefault(True)
                    button.setFocus()
        layout.addWidget(foot)
        self.setFixedWidth(width)
        self.adjustSize()
        self.content_fade = MotionChannel(self,1)
        self.content_fade.set_reduced_motion(self.reduced)
        effect = QGraphicsOpacityEffect(body)
        body.setGraphicsEffect(effect)
        effect.setOpacity(1)
        self.content_fade.changed.connect(effect.setOpacity)
        self.content_fade.settled.connect(self._settled)
        self.started = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 9, 9)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def showEvent(self,event):
        super().showEvent(event)
        if self.started:
            return
        self.started = True
        area = self.screen().availableGeometry()
        g = self.frameGeometry()
        g.moveLeft(max(area.left(),min(g.left(),area.right()-g.width()+1)))
        g.moveTop(max(area.top(),min(g.top(),area.bottom()-g.height()+1)))
        self.move(g.topLeft())
        if not self.reduced:
            self.content_fade.jump(0)
            self.content_fade.animate(
                1, Timing.ARRIVAL, Easing.ENTRANCE
            )

    def finish(self,code):
        if self.closing:
            return
        self.closing = True
        self.code = int(code)
        if self.reduced:
            QDialog.done(self,self.code)
        else:
            self.content_fade.animate(
                0, Timing.EXIT, Easing.EXIT
            )

    def _settled(self):
        if self.closing:
            QDialog.done(self,self.code)

    def reject(self):
        self.finish(self.cancel_code)

    def closeEvent(self,event):
        event.ignore()
        self.reject()
