from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QLinearGradient, QColor, QPainter, QPixmap, QImage
from ui.icons import logo
from ui.design import Timing, Easing
from ui.motion import easing_curve

def glare(p, rect, strength):
    g=QLinearGradient(rect.topLeft(),rect.bottomRight())
    g.setColorAt(0,QColor(255,255,255,int(35*strength)))
    g.setColorAt(.48,QColor(255,255,255,0)); g.setColorAt(1,QColor(255,255,255,0))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(g); p.drawRoundedRect(rect,12,12)

def metallic_logo():
    pix = logo().pixmap(64, 64)
    if pix.isNull():
        return pix
    return pix.scaled(
        22, 22,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation
    )



def cancel_orb_transition(tray):
    if not getattr(tray, "tray_transition", False):
        return False

    animation = getattr(
        tray, "_orb_transition_animation", None
    )

    overlay = getattr(
        tray, "_orb_transition_overlay", None
    )

    if animation is not None:
        animation.stop()

    tray.tray_transition = False
    tray._orb_transition_animation = None
    tray._orb_transition_overlay = None

    if overlay is not None:
        overlay.hide()
        overlay.deleteLater()

    tray.setWindowOpacity(
        getattr(tray, "_orb_transition_opacity", 1.0)
    )

    tray.files.layout_timer.start(0)
    return True


def animate_orb_transition(tray, change):
    from PySide6.QtCore import (
        QRect, QRectF, QVariantAnimation, QEasingCurve
    )
    from PySide6.QtWidgets import QWidget

    if (
        getattr(tray, "tray_transition", False)
        or tray.files.dragging
        or getattr(tray.files, "_stack_animating", False)
    ):
        return

    from ui.motion import reduced_motion_enabled

    if reduced_motion_enabled():
        change()
        return

    collapsing = not tray.collapsed
    before_rect = QRect(tray.geometry())
    before_pix = tray.grab()
    original_opacity = tray.windowOpacity()
    tray._orb_transition_opacity = original_opacity

    tray.tray_transition = True
    overlay = None

    try:
        change()

        after_rect = QRect(tray.geometry())
        after_pix = tray.grab()

        if before_rect == after_rect:
            tray.tray_transition = False
            return

        bounds = before_rect.united(after_rect)

        tray_rect = before_rect if collapsing else after_rect
        orb_rect = after_rect if collapsing else before_rect

        tray_pix = before_pix if collapsing else after_pix
        orb_pix = after_pix if collapsing else before_pix

        dark = tray.dark

        class TransitionOverlay(QWidget):
            def __init__(self):
                super().__init__(
                    None,
                    Qt.WindowType.FramelessWindowHint
                    | Qt.WindowType.Tool
                    | Qt.WindowType.WindowStaysOnTopHint
                    | Qt.WindowType.WindowDoesNotAcceptFocus
                )

                self.setAttribute(
                    Qt.WidgetAttribute.WA_TranslucentBackground
                )
                self.setAttribute(
                    Qt.WidgetAttribute.WA_ShowWithoutActivating
                )

                self.progress = 0.0
                self.setGeometry(bounds)

            def paintEvent(self, event):
                painter = QPainter(self)
                painter.setRenderHint(
                    QPainter.RenderHint.Antialiasing
                )
                painter.setRenderHint(
                    QPainter.RenderHint.SmoothPixmapTransform
                )

                t = self.progress
                opened = 1.0 - t if collapsing else t

                def mix(a, b):
                    return a + (b - a) * opened

                target = QRectF(
                    mix(orb_rect.x(), tray_rect.x()) - bounds.x(),
                    mix(orb_rect.y(), tray_rect.y()) - bounds.y(),
                    mix(orb_rect.width(), tray_rect.width()),
                    mix(orb_rect.height(), tray_rect.height())
                )

                tray_target = QRectF(
                    tray_rect.x() - bounds.x(),
                    tray_rect.y() - bounds.y(),
                    tray_rect.width(),
                    tray_rect.height()
                )

                orb_target = QRectF(
                    orb_rect.x() - bounds.x(),
                    orb_rect.y() - bounds.y(),
                    orb_rect.width(),
                    orb_rect.height()
                )

                # Morph the background, not the snapshots.
                radius = mix(28.0, 12.0)

                content_alpha = max(
                    0.0, min(1.0, (opened - 0.45) / 0.55)
                )

                orb_alpha = max(
                    0.0, 1.0 - opened / 0.45
                )

                bg = QColor(
                    "#232427" if dark else "#f8f8f9"
                )
                bg.setAlpha(
                    int(mix(
                        204,
                        round(255 * max(50, min(
                            100, tray.settings.value(
                                "tray_opacity", 90, type=int
                            )
                        )) / 100)
                    ) * (1.0 - max(
                        content_alpha, orb_alpha
                    )))
                )

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(bg)
                painter.drawRoundedRect(
                    target, radius, radius
                )

                from PySide6.QtGui import QPainterPath

                clip = QPainterPath()
                clip.addRoundedRect(
                    target, radius, radius
                )

                painter.save()
                painter.setClipPath(clip)

                # Draw both snapshots at their original size.
                # Never stretch the Orb or the tray contents.
                painter.setOpacity(content_alpha)
                painter.drawPixmap(
                    tray_target,
                    tray_pix,
                    QRectF(tray_pix.rect())
                )

                painter.setOpacity(orb_alpha)
                painter.drawPixmap(
                    orb_target,
                    orb_pix,
                    QRectF(orb_pix.rect())
                )

                painter.restore()

                # Keep the original logo visible mid-transition.
                logo_alpha = 1.0 - max(
                    content_alpha, orb_alpha
                )

                if logo_alpha > 0:
                    pix = logo().pixmap(32, 32)
                    size = mix(32.0, 22.0)

                    cx = orb_target.center().x()
                    cy = orb_target.center().y()

                    painter.setOpacity(logo_alpha)
                    painter.drawPixmap(
                        QRectF(
                            cx - size / 2,
                            cy - size / 2,
                            size,
                            size
                        ),
                        pix,
                        QRectF(pix.rect())
                    )

                painter.end()

        overlay = TransitionOverlay()

        animation = QVariantAnimation(overlay)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setDuration(
            Timing.ORB_COLLAPSE
            if collapsing else Timing.ORB_EXPAND
        )
        animation.setEasingCurve(
            easing_curve(
                Easing.CONTRACTION
                if collapsing else Easing.SPATIAL
            )
        )

        def frame(value):
            overlay.progress = float(value)
            overlay.update()

        def finish():
            tray.setWindowOpacity(original_opacity)
            tray.tray_transition = False

            overlay.hide()
            overlay.deleteLater()

            tray._orb_transition_overlay = None
            tray._orb_transition_animation = None

            tray.files.layout_timer.start(0)

            if not tray.collapsed:
                tray.refresh()

        animation.valueChanged.connect(frame)
        animation.finished.connect(finish)

        tray._orb_transition_overlay = overlay
        tray._orb_transition_animation = animation

        overlay.show()
        overlay.raise_()
        tray.setWindowOpacity(0.0)

        animation.start()

    except Exception:
        tray.setWindowOpacity(original_opacity)
        tray.tray_transition = False

        if overlay is not None:
            overlay.hide()
            overlay.deleteLater()

        tray._orb_transition_overlay = None
        tray._orb_transition_animation = None
        raise
