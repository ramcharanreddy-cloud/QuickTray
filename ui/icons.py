import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap


@lru_cache(maxsize=1)
def _cached_logo():
    base = Path(getattr(sys, "_MEIPASS",
                        Path(__file__).resolve().parent.parent))
    icon = QIcon(str(base / "QuickTray.ico"))
    if icon.pixmap(64,64).isNull():
        icon = QIcon(str(base / "QuickTray.png"))
    return icon

def logo():
    return QIcon(_cached_logo())


def toolbar_icon(name, color, angle=0):
    if angle:
        return _render_toolbar_icon(name, color, angle)
    return QIcon(_cached_toolbar_icon(name, color))


@lru_cache(maxsize=128)
def _cached_toolbar_icon(name, color):
    return _render_toolbar_icon(name, color)


def _render_toolbar_icon(name, color, angle=0):
    pix=QPixmap(64,64); pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(64/24,64/24)
    p.translate(12,12); p.rotate(angle); p.translate(-12,-12)
    pen=QPen(QColor(color),1.8); pen.setCapStyle(Qt.PenCapStyle.RoundCap); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin); p.setPen(pen)
    def line(x,y,a,b): p.drawLine(QPointF(x,y),QPointF(a,b))
    if name == "add":
        path = QPainterPath(QPointF(6,3))
        path.lineTo(14,3)
        path.lineTo(20,9)
        path.lineTo(20,19)
        path.quadTo(20,21,18,21)
        path.lineTo(6,21)
        path.quadTo(4,21,4,19)
        path.lineTo(4,5)
        path.quadTo(4,3,6,3)
        path.closeSubpath()
        p.drawPath(path)
        line(14,3,14,9)
        line(14,9,20,9)
        line(12,12,12,18)
        line(9,15,15,15)

    elif name == "nav_files":
        p.drawRoundedRect(
            QRectF(3,7,13,14),2,2
        )
        path = QPainterPath(QPointF(8,4))
        path.lineTo(18,4)
        path.quadTo(21,4,21,7)
        path.lineTo(21,17)
        p.drawPath(path)
        line(7,12,12,12)
        line(7,16,12,16)

    elif name == "nav_clipboard":
        path = QPainterPath(QPointF(8,5))
        path.lineTo(6,5)
        path.quadTo(4,5,4,7)
        path.lineTo(4,19)
        path.quadTo(4,21,6,21)
        path.lineTo(18,21)
        path.quadTo(20,21,20,19)
        path.lineTo(20,7)
        path.quadTo(20,5,18,5)
        path.lineTo(16,5)
        p.drawPath(path)
        p.drawRoundedRect(
            QRectF(8,3,8,5),2,2
        )
        line(8,12,16,12)
        line(8,16,14,16)

    elif name=='folders':
        p.drawRoundedRect(QRectF(3,7,18,13),2,2)
        line(4,7,4,4)
        line(4,4,10,4)
        line(10,4,13,7)
        line(8,13,11,16)
        line(11,16,17,10)
    elif name=='stack':
        line(3,8,12,3)
        line(12,3,21,8)
        line(21,8,12,13)
        line(12,13,3,8)
        line(3,12,12,17)
        line(12,17,21,12)
        line(3,16,12,21)
        line(12,21,21,16)
    elif name=='unstack':
        for x in (3,13):
            for y in (3,13):
                p.drawRoundedRect(
                    QRectF(x,y,8,8),1.5,1.5
                )
    elif name=='refresh':
        p.drawArc(QRectF(4,4,16,16),35*16,290*16); line(20,4,20,10); line(20,10,14,10)
    elif name=='pin':
        path=QPainterPath(QPointF(9,3)); path.lineTo(15,3); path.lineTo(14,10); path.lineTo(18,14); path.lineTo(6,14); path.lineTo(10,10); path.closeSubpath(); p.drawPath(path); line(12,14,12,21)
    elif name=='settings':
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color))
        for x in (6,12,18): p.drawEllipse(QRectF(x-1.5,10.5,3,3))
    elif name=='gear':
        import math
        p.drawEllipse(QRectF(9,9,6,6)); p.drawEllipse(QRectF(5,5,14,14))
        for i in range(8):
            a=i*math.pi/4; line(12+7*math.cos(a),12+7*math.sin(a),12+10*math.cos(a),12+10*math.sin(a))
    elif name == "general":
        line(3,7,21,7)
        line(3,17,21,17)
        line(8,4,8,10)
        line(16,14,16,20)

    elif name == "appearance":
        p.drawEllipse(QRectF(7,7,10,10))
        for coords in (
            (12,2,12,4), (12,20,12,22),
            (2,12,4,12), (20,12,22,12),
            (5,5,7,7), (17,17,19,19),
            (5,19,7,17), (17,7,19,5)
        ):
            line(*coords)

    elif name == "position":
        line(12,3,12,21)
        line(3,12,21,12)
        for coords in (
            (9,6,12,3), (12,3,15,6),
            (9,18,12,21), (12,21,15,18),
            (6,9,3,12), (3,12,6,15),
            (18,9,21,12), (21,12,18,15)
        ):
            line(*coords)

    elif name == "copy":
        line(4,3,15,3)
        line(4,3,4,15)
        line(4,15,7,15)
        line(9,7,20,7)
        line(20,7,20,21)
        line(20,21,9,21)
        line(9,21,9,7)

    elif name == "check":
        line(5,12,10,17)
        line(10,17,19,7)

    elif name in ("maintenance", "remove"):
        line(3,6,21,6)
        line(9,3,15,3)
        line(9,3,9,6)
        line(15,3,15,6)
        path = QPainterPath(QPointF(5,6))
        path.lineTo(7,19)
        path.quadTo(7,21,9,21)
        path.lineTo(15,21)
        path.quadTo(17,21,17,19)
        path.lineTo(19,6)
        p.drawPath(path)
        line(10,10,10,17)
        line(14,10,14,17)

    elif name == "about":
        p.drawEllipse(QRectF(3,3,18,18))
        line(12,11,12,17)
        line(12,7,12,8)

    elif name == "licence":
        p.drawRoundedRect(QRectF(5,3,14,18),2,2)
        line(8,7,16,7)
        line(8,11,16,11)
        line(8,15,13,15)

    elif name == "hide":
        path = QPainterPath(QPointF(3,12))
        path.quadTo(12,1,21,12)
        path.quadTo(12,23,3,12)
        p.drawPath(path)
        p.drawEllipse(QRectF(9,9,6,6))
        line(3,3,21,21)

    elif name == "exit":
        path = QPainterPath(QPointF(10,3))
        path.lineTo(5,3)
        path.quadTo(3,3,3,5)
        path.lineTo(3,19)
        path.quadTo(3,21,5,21)
        path.lineTo(10,21)
        p.drawPath(path)
        line(9,12,21,12)
        line(16,7,21,12)
        line(21,12,16,17)

    elif name == "search":
        p.drawEllipse(QRectF(3,3,14,14))
        line(15,15,21,21)

    elif name == "pause":
        p.drawRoundedRect(QRectF(7,4,3,16),1,1)
        p.drawRoundedRect(QRectF(14,4,3,16),1,1)

    elif name == "resume":
        path = QPainterPath(QPointF(8,4))
        path.lineTo(20,12)
        path.lineTo(8,20)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "collapse":
        line(5,12,19,12)

    elif name == "expand":
        line(14,4,20,4)
        line(20,4,20,10)
        line(20,4,13,11)
        line(4,14,4,20)
        line(4,20,10,20)
        line(4,20,11,13)

    elif name == "copied":
        line(4,12,9,17)
        line(9,17,20,6)

    else:
        line(6,6,18,18)
        line(18,6,6,18)
    p.end(); return QIcon(pix)


def file_icon(path):
    ext=Path(path).suffix[1:].upper()
    colors={'PY':'#5086ce','PDF':'#d75d69','DOCX':'#487dd2','XLSX':'#31996b','CSV':'#31996b','PPTX':'#d77b49','ZIP':'#b38b42','MP4':'#8d6bd0','MP3':'#c36c9f','JS':'#b39a38','HTML':'#d77b49','CSS':'#547fc8'}
    pix=QPixmap(152,120); pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(2,2)
    path=QPainterPath(QPointF(20,3)); path.lineTo(46,3); path.lineTo(57,14); path.lineTo(57,54); path.quadTo(57,58,53,58); path.lineTo(20,58); path.quadTo(16,58,16,54); path.lineTo(16,7); path.quadTo(16,3,20,3); path.closeSubpath()
    p.fillPath(path,QColor('#e8e8f0')); p.setPen(QPen(QColor('#a5a5b8'),1)); p.drawLine(46,3,46,14); p.drawLine(46,14,57,14)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(colors.get(ext,'#777b96'))); p.drawRoundedRect(QRectF(12,32,49,19),5,5)
    p.setPen(QColor('white')); f=QFont('Segoe UI',8); f.setBold(True); p.setFont(f); p.drawText(QRectF(12,32,49,19),Qt.AlignmentFlag.AlignCenter,ext[:5]); p.end(); return QIcon(pix)
