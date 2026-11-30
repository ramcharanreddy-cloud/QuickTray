from ui.dialogs import Dialogs
import sys, subprocess, winreg
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu, QMessageBox
from core.security import default_folders

class SettingsMixin:
    def save(self):
        self.settings.setValue('geometry_v9',self.expanded_geometry if self.collapsed else self.saveGeometry()); self.settings.setValue('layout_style',self.layout_style); self.settings.setValue('always_on_top',bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)); self.settings.setValue('favourites',self.favourites); self.settings.setValue('auto_hide',self.auto_hide); self.settings.sync()



    def options(self):
        from PySide6.QtCore import (
            Qt, QRectF, QVariantAnimation, QEasingCurve, QSize
        )
        from PySide6.QtGui import (
            QColor, QPainter, QPen, QPalette, QPixmap, QIcon
        )
        from PySide6.QtWidgets import (
            QApplication, QDialog, QWidget, QFrame, QLabel,
            QPushButton, QAbstractButton, QVBoxLayout,
            QHBoxLayout, QGridLayout, QStackedWidget,
            QScrollArea, QMessageBox, QButtonGroup,
            QToolButton
        )
        from ui.icons import logo, toolbar_icon

        tray = self
        blue = "#60a5fa"

        pending = {
            "top": bool(
                tray.windowFlags() &
                Qt.WindowType.WindowStaysOnTopHint
            ),
            "layout": tray.layout_style,
            "reset": False,
            "exit": False
        }

        keypath = (
            r"Software\Microsoft\Windows\CurrentVersion\Run"
        )

        def startup_enabled():
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    winreg.QueryValueEx(key, "QuickTray")
                    return True
            except OSError:
                return False

        dialog = QDialog(tray)
        dialog.setObjectName("settingsWindow")
        dialog.setWindowTitle("QuickTray Settings")
        dialog.setWindowIcon(logo())
        dialog.setMinimumSize(620, 400)

        colors = {}

        class Switch(QAbstractButton):
            def __init__(self, checked=False):
                super().__init__()
                self.setCheckable(True)
                self.setChecked(checked)
                self.setFixedSize(44, 28)
                self.setCursor(
                    Qt.CursorShape.PointingHandCursor
                )
                self.setFocusPolicy(
                    Qt.FocusPolicy.StrongFocus
                )
                self.position = float(checked)

                self.anim = QVariantAnimation(self)
                self.anim.setDuration(220)
                self.anim.setEasingCurve(
                    QEasingCurve.Type.OutCubic
                )
                self.anim.valueChanged.connect(
                    self.move_thumb
                )
                self.toggled.connect(self.animate)

            def move_thumb(self, value):
                self.position = float(value)
                self.update()

            def animate(self, checked):
                self.anim.stop()
                self.anim.setStartValue(self.position)
                self.anim.setEndValue(float(checked))
                self.anim.start()

            def paintEvent(self, event):
                p = QPainter(self)
                p.setRenderHint(
                    QPainter.RenderHint.Antialiasing
                )

                if not self.isEnabled():
                    p.setOpacity(0.45)

                if self.isDown():
                    p.translate(22, 14)
                    p.scale(.94, .94)
                    p.translate(-22, -14)

                if self.isEnabled() and self.underMouse():
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(128, 128, 128, 24))
                    p.drawRoundedRect(
                        QRectF(0, 0, 44, 28), 14, 14
                    )

                track = QRectF(4, 4, 36, 20)

                p.setPen(QPen(QColor(
                    blue if self.isChecked()
                    else colors["border"]
                ), 1))

                p.setBrush(QColor(
                    blue if self.isChecked()
                    else colors["off"]
                ))
                p.drawRoundedRect(track, 10, 10)

                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(
                    "#ffffff" if self.isChecked()
                    else "#b6b7be"
                ))
                p.drawEllipse(QRectF(
                    8 + 16 * self.position, 8, 12, 12
                ))

                if self.hasFocus():
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor(blue), 1))
                    p.drawRoundedRect(
                        QRectF(1, 1, 42, 26), 13, 13
                    )

                p.end()

        def make_icon(name, color):
            from ui.icons import toolbar_icon

            if name in (
                "general", "appearance", "position",
                "maintenance", "about", "licence", "hide"
            ):
                return toolbar_icon(name, color)

            pix = QPixmap(48, 48)
            pix.fill(Qt.GlobalColor.transparent)

            p = QPainter(pix)
            p.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            p.scale(2, 2)

            pen = QPen(QColor(color), 1.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)

            def line(x, y, a, b):
                p.drawLine(x, y, a, b)

            if name == "general":
                line(3, 7, 21, 7)
                line(3, 17, 21, 17)
                line(8, 4, 8, 10)
                line(16, 14, 16, 20)

            elif name == "appearance":
                p.drawEllipse(QRectF(7, 7, 10, 10))
                line(12, 2, 12, 5)
                line(12, 19, 12, 22)
                line(2, 12, 5, 12)
                line(19, 12, 22, 12)
                line(5, 5, 7, 7)
                line(17, 17, 19, 19)
                line(5, 19, 7, 17)
                line(17, 7, 19, 5)

            elif name == "position":
                line(12, 3, 12, 21)
                line(3, 12, 21, 12)
                for x, y, a, b in (
                    (9,6,12,3), (12,3,15,6),
                    (9,18,12,21), (12,21,15,18),
                    (6,9,3,12), (3,12,6,15),
                    (18,9,21,12), (21,12,18,15)
                ):
                    line(x,y,a,b)

            elif name == "maintenance":
                p.drawRoundedRect(
                    QRectF(5, 8, 14, 12), 2, 2
                )
                line(3, 8, 21, 8)
                line(9, 5, 15, 5)
                line(10, 11, 10, 17)
                line(14, 11, 14, 17)

            elif name == "about":
                p.drawEllipse(QRectF(3, 3, 18, 18))
                line(12, 11, 12, 17)
                line(12, 7, 12, 8)

            elif name == "github":
                from PySide6.QtGui import QPainterPath

                outline = QPainterPath()
                outline.moveTo(8, 20)
                outline.cubicTo(2, 18, 2, 10, 6, 7)
                outline.lineTo(6, 3)
                outline.lineTo(10, 6)
                outline.cubicTo(11, 5, 13, 5, 14, 6)
                outline.lineTo(18, 3)
                outline.lineTo(18, 7)
                outline.cubicTo(22, 10, 22, 18, 16, 20)
                p.drawPath(outline)

                line(9, 20, 9, 17)
                line(15, 20, 15, 17)
                line(9, 17, 15, 17)
                p.drawEllipse(QRectF(8, 10, 2, 2))
                p.drawEllipse(QRectF(14, 10, 2, 2))

            elif name == "licence":
                p.drawRoundedRect(
                    QRectF(5, 3, 14, 18), 2, 2
                )
                line(8, 7, 16, 7)
                line(8, 11, 16, 11)
                line(8, 15, 13, 15)

            elif name == "power":
                p.drawArc(
                    QRectF(4, 4, 16, 16), 130*16, 280*16
                )
                line(12, 2, 12, 11)

            elif name == "hide":
                p.drawEllipse(QRectF(3, 7, 18, 10))
                p.drawEllipse(QRectF(9, 9, 6, 6))
                line(3, 3, 21, 21)

            else:
                p.end()
                return toolbar_icon(
                    {
                        "updates": "refresh",
                        "folder": "folders"
                    }.get(name, name),
                    color
                )

            p.end()
            return QIcon(pix)

        root = QHBoxLayout(dialog)
        root.setContentsMargins(16, 16, 18, 16)
        root.setSpacing(20)

        sidebar = QWidget()
        sidebar.setFixedWidth(164)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(4)

        heading = QLabel("Settings")
        heading.setObjectName("sideTitle")
        side.addWidget(heading)
        side.addSpacing(14)

        root.addWidget(sidebar)

        stack = QStackedWidget()
        root.addWidget(stack, 1)

        nav_buttons = []
        icon_labels = []
        theme_buttons = {}
        layout_buttons = {}

        navigation = QButtonGroup(dialog)
        navigation.setExclusive(True)

        def button(text, callback, primary=False):
            b = QPushButton(text)
            b.setObjectName(
                "primaryButton" if primary
                else "capsuleButton"
            )
            b.setMinimumHeight(32)
            b.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            b.clicked.connect(callback)
            return b

        class NavigationButton(QPushButton):
            def focusInEvent(self, event):
                keyboard = event.reason() in (
                    Qt.FocusReason.TabFocusReason,
                    Qt.FocusReason.BacktabFocusReason,
                    Qt.FocusReason.ShortcutFocusReason
                )
                self.setProperty("keyboardFocus", keyboard)
                self.style().unpolish(self)
                self.style().polish(self)
                super().focusInEvent(event)

            def focusOutEvent(self, event):
                self.setProperty("keyboardFocus", False)
                self.style().unpolish(self)
                self.style().polish(self)
                super().focusOutEvent(event)

        def page(title, name):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            )
            scroll.setFrameShape(QFrame.Shape.NoFrame)

            content = QWidget()
            content.setObjectName("settingsPage")
            layout = QVBoxLayout(content)
            layout.setContentsMargins(2, 5, 6, 12)
            layout.setSpacing(8)

            label = QLabel(title)
            label.setObjectName("pageTitle")
            layout.addWidget(label)
            layout.addSpacing(10)

            scroll.setWidget(content)
            index = stack.addWidget(scroll)

            nav = NavigationButton("  " + title)
            nav.setObjectName("sideNav")
            nav.setCheckable(True)
            nav.setFixedHeight(38)
            nav.setIconSize(QSize(21, 21))
            nav.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            navigation.addButton(nav, index)
            nav.clicked.connect(
                lambda checked=False, i=index:
                    stack.setCurrentIndex(i)
            )
            nav_buttons.append((nav, name))
            side.addWidget(nav)

            return layout

        def tile(layout, icon, title, description, control):
            frame = QFrame()
            frame.setObjectName("settingTile")
            frame.setMinimumHeight(60)

            row = QHBoxLayout(frame)
            row.setContentsMargins(12, 9, 12, 9)
            row.setSpacing(12)

            image = QLabel()
            image.setObjectName("tileIcon")
            image.setFixedSize(34, 34)
            image.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )
            icon_labels.append((image, icon))
            row.addWidget(image)

            text = QVBoxLayout()
            text.setSpacing(4)

            title_label = QLabel(title)
            title_label.setObjectName("settingTitle")
            title_label.setWordWrap(True)
            text.addWidget(title_label)

            if description:
                desc = QLabel(description)
                desc.setObjectName("settingDescription")
                desc.setWordWrap(True)
                text.addWidget(desc)

            row.addLayout(text, 1)
            row.addWidget(
                control, 0,
                Qt.AlignmentFlag.AlignVCenter
            )
            layout.addWidget(frame)
            return frame

        def toggle(layout, icon, title, description,
                   checked, callback):
            control = Switch(checked)
            control.setAccessibleName(title)
            control.toggled.connect(callback)
            tile(
                layout, icon, title, description, control
            )
            return control

        def confirm(title, text):
            box = QMessageBox(dialog)
            box.setWindowTitle(title)
            box.setTextFormat(Qt.TextFormat.PlainText)
            box.setText(text)
            box.setIcon(QMessageBox.Icon.Question)
            box.setStandardButtons(
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )
            box.setDefaultButton(
                QMessageBox.StandardButton.No
            )
            return (
                box.exec() ==
                QMessageBox.StandardButton.Yes
            )

        def change_startup(enabled):
            try:
                with winreg.CreateKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    if enabled:
                        if getattr(sys, "frozen", False):
                            command = subprocess.list2cmdline(
                                [sys.executable, "--hidden"]
                            )
                        else:
                            exe = Path(
                                sys.executable
                            ).with_name("pythonw.exe")
                            script = (
                                Path(__file__).resolve()
                                .parent.parent / "quicktray.py"
                            )
                            command = subprocess.list2cmdline(
                                [str(exe), str(script), "--hidden"]
                            )
                        winreg.SetValueEx(
                            key, "QuickTray", 0,
                            winreg.REG_SZ, command
                        )
                    else:
                        try:
                            winreg.DeleteValue(key, "QuickTray")
                        except FileNotFoundError:
                            pass
            except OSError as exc:
                previous = startup_switch.blockSignals(True)
                startup_switch.setChecked(startup_enabled())
                startup_switch.position = float(
                    startup_switch.isChecked()
                )
                startup_switch.blockSignals(previous)
                startup_switch.update()
                QMessageBox.warning(
                    dialog, "QuickTray", str(exc)
                )

        def change_auto_hide(enabled):
            tray.auto_hide = enabled
            tray.save()

        # GENERAL

        general = page("General", "general")

        toggle(
            general, "pin", "Always on top",
            "Keep the tray above other windows",
            pending["top"],
            lambda value: pending.update(top=value)
        )

        startup_switch = toggle(
            general, "power", "Start with Windows",
            "Launch automatically when you sign in",
            startup_enabled(), change_startup
        )

        toggle(
            general, "hide", "Hide after drop",
            "Hide after a successful file transfer",
            tray.auto_hide, change_auto_hide
        )

        general.addStretch()

        # APPEARANCE

        appearance = page("Appearance", "appearance")

        def section(layout, title):
            label = QLabel(title)
            label.setObjectName("sectionTitle")
            layout.addWidget(label)

        def preview(kind):
            pix = QPixmap(140, 68)
            pix.fill(Qt.GlobalColor.transparent)

            p = QPainter(pix)
            p.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            p.setPen(Qt.PenStyle.NoPen)

            bg = (
                "#dfe2e8" if kind == "light"
                else "#353740"
            )
            p.setBrush(QColor(bg))
            p.drawRoundedRect(
                QRectF(0, 0, 140, 68), 8, 8
            )

            if kind == "system":
                p.setBrush(QColor("#dfe2e8"))
                p.drawRect(QRectF(70, 5, 65, 58))

            p.setBrush(QColor(
                "#fafafa" if kind == "light"
                else "#232427"
            ))
            p.drawRoundedRect(
                QRectF(16, 15, 108, 38), 6, 6
            )

            p.setBrush(QColor("#9399aa"))
            for x in (25, 48, 71, 94):
                p.drawRoundedRect(
                    QRectF(x, 31, 17, 15), 3, 3
                )

            p.end()
            return QIcon(pix)

        def choice(text, kind, callback):
            from PySide6.QtWidgets import QSizePolicy
            b = QToolButton()
            b.setText(text)
            b.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonTextUnderIcon
            )
            b.setAutoRaise(False)
            b.setObjectName("visualChoice")
            b.setCheckable(True)
            b.setMinimumHeight(100)
            b.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed
            )
            b.setIcon(preview(kind))
            b.setIconSize(QSize(104, 52))
            b.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            b.clicked.connect(callback)
            return b

        def select_theme(value):
            tray.theme = value
            tray.settings.setValue("appearance", value)
            tray.settings.sync()
            tray.apply_theme()
            for key, control in theme_buttons.items():
                control.setChecked(key == value)
            apply_settings_theme()

        section(appearance, "Colour theme")

        themes = QGridLayout()
        themes.setSpacing(8)
        theme_group = QButtonGroup(dialog)

        for key, label in (
            ("dark", "Dark"),
            ("light", "Light"),
            ("system", "System")
        ):
            b = choice(
                label, key,
                lambda checked=False, k=key:
                    select_theme(k)
            )
            theme_group.addButton(b)
            b.setChecked(tray.theme == key)
            theme_buttons[key] = b
            column = ("dark", "light", "system").index(key)
            themes.addWidget(b, 0, column)

        for column in range(3):
            themes.setColumnStretch(column, 1)
            themes.setColumnMinimumWidth(column, 120)

        appearance.addLayout(themes)
        appearance.addSpacing(12)

        appearance.addStretch()

        # POSITION

        position = page("Position", "position")

        docking = Switch(False)
        docking.setEnabled(False)

        tile(
            position, "position", "Snap to screen edges",
            "Coming with adaptive docking",
            docking
        )

        def reset_position():
            if confirm(
                "Reset tray position",
                "Move QuickTray to the top-centre of its screen?"
            ):
                pending["reset"] = True
                dialog.accept()

        tile(
            position, "position", "Tray position",
            "Move the tray to the top of the screen",
            button("Reset", reset_position)
        )
        position.addStretch()

        # MAINTENANCE

        maintenance = page("Maintenance", "maintenance")

        def clear_favourites():
            if confirm(
                "Clear favourites",
                "Remove all saved favourites? "
                "Your actual files will not be deleted."
            ):
                tray.favourites = []
                tray.save()
                tray.scan_signature = None
                tray.change_timer.start()

        def clear_folders():
            if confirm(
                "Remove custom folders",
                "Stop watching all custom folders? "
                "Your actual files will not be deleted."
            ):
                tray.custom_folders = []
                tray.apply_watched_folders()
                tray.save()

        tile(
            maintenance, "maintenance", "Clear favourites",
            "Remove saved favourites",
            button("Clear", clear_favourites)
        )

        tile(
            maintenance, "folder", "Custom watched folders",
            "Keep your actual files untouched",
            button("Remove", clear_folders)
        )

        def request_exit():
            if confirm(
                "Exit QuickTray",
                "Close QuickTray completely?"
            ):
                pending["exit"] = True
                dialog.accept()

        tile(
            maintenance, "power", "Exit QuickTray",
            "Close the application",
            button("Exit", request_exit)
        )
        maintenance.addStretch()

        # UPDATES

        updates = page("Updates", "updates")

        update_card = QFrame()
        update_card.setObjectName("settingTile")
        update_layout = QVBoxLayout(update_card)
        update_layout.setContentsMargins(16, 16, 16, 16)
        update_layout.setSpacing(12)

        update_icon = QLabel()
        update_icon.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_icon.setPixmap(
            make_icon("updates", blue).pixmap(36, 36)
        )
        update_layout.addWidget(update_icon)

        update_title = QLabel("QuickTray")
        update_title.setObjectName("heroTitle")
        update_title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_title)

        update_status = QLabel("Update service coming soon")
        update_status.setObjectName("settingDescription")
        update_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_status)

        check = button(
            "Check for updates", lambda: None, True
        )
        check.setEnabled(False)
        update_layout.addWidget(
            check, 0, Qt.AlignmentFlag.AlignHCenter
        )

        updates.addWidget(update_card)

        automatic = Switch(False)
        automatic.setEnabled(False)

        tile(
            updates, "updates", "Automatic update checks",
            "Available after installer integration",
            automatic
        )

        release_notes = button("View", lambda: None)
        release_notes.setEnabled(False)

        tile(
            updates, "about", "Release notes",
            "Stable release channel planned",
            release_notes
        )
        updates.addStretch()

        # ABOUT

        about = page("About", "about")

        about_card = QFrame()
        about_card.setObjectName("settingTile")
        about_layout = QVBoxLayout(about_card)
        about_layout.setContentsMargins(16, 14, 16, 14)
        about_layout.setSpacing(6)

        app_logo = QLabel()
        app_logo.setPixmap(logo().pixmap(52, 52))
        app_logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_logo)

        app_name = QLabel("QuickTray")
        app_name.setObjectName("heroTitle")
        app_name.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_name)

        app_version = QLabel("Development build")
        app_version.setObjectName("settingDescription")
        app_version.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_version)

        about.addWidget(about_card)

        for title, description in (
            ("GitHub repository", "Link pending verification"),
            ("Licence", "Release information pending")
        ):
            control = button("View", lambda: None)
            control.setEnabled(False)
            tile(
                about,
                "github" if title == "GitHub repository"
                else "licence",
                title, description, control
            )

        about.addStretch()

        side.addStretch()

        # THEME

        def apply_settings_theme():
            dark = (
                tray.theme == "dark" or
                (
                    tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            colors.update(
                bg="#1d1e21" if dark else "#f0f1f4",
                tile="#292b30" if dark else "#ffffff",
                fg="#f5f5f7" if dark else "#24262d",
                muted="#b0b3bd" if dark else "#60636d",
                hover="#383a40" if dark else "#e2e4e9",
                border="#55575d" if dark else "#9ca3af",
                off="#383a3e" if dark else "#d1d5db",
                icon="#343943" if dark else "#e7edf6",
                active="#253b53" if dark else "#dbeafe"
            )

            c = colors

            dialog.setStyleSheet(f"""
                QDialog, QWidget#settingsPage,
                QScrollArea, QStackedWidget {{
                    background:{c["bg"]};
                    color:{c["fg"]};
                    border:0;
                }}

                QLabel {{
                    background:transparent;
                    color:{c["fg"]};
                    font-family:"Segoe UI";
                    font-size:13px;
                    border:0;
                }}

                QLabel#sideTitle {{
                    font-size:21px;
                    font-weight:600;
                    padding-left:10px;
                }}

                QLabel#pageTitle {{
                    font-size:27px;
                    font-weight:600;
                }}

                QLabel#heroTitle {{
                    font-size:23px;
                    font-weight:600;
                }}

                QLabel#sectionTitle {{
                    font-size:14px;
                    font-weight:600;
                    padding:4px 0;
                }}

                QLabel#settingTitle {{
                    font-size:14px;
                    font-weight:500;
                }}

                QLabel#settingDescription {{
                    color:{c["muted"]};
                    font-size:12px;
                }}

                QFrame#settingTile {{
                    background:{c["tile"]};
                    border:0;
                    border-radius:13px;
                }}

                QLabel#tileIcon {{
                    background:{c["icon"]};
                    border-radius:10px;
                }}

                QPushButton {{
                    color:{c["fg"]};
                    font-family:"Segoe UI";
                    font-size:12px;
                    border:0;
                }}

                QPushButton#sideNav {{
                    background:transparent;
                    color:{c["muted"]};
                    border:1px solid transparent;
                    border-radius:19px;
                    font-size:14px;
                    text-align:left;
                    padding:0 13px;
                }}

                QPushButton#sideNav:hover {{
                    background:{c["hover"]};
                    color:{c["fg"]};
                }}

                QPushButton#sideNav:checked {{
                    background:{c["active"]};
                    color:{blue if dark else "#2563eb"};
                    font-weight:600;
                }}

                QPushButton#capsuleButton {{
                    background:{c["hover"]};
                    color:{c["fg"]};
                    border:1px solid {c["border"]};
                    border-radius:16px;
                    padding:7px 16px;
                    font-size:12px;
                    font-weight:500;
                }}

                QPushButton#primaryButton {{
                    background:{blue};
                    color:#152d46;
                    border-radius:16px;
                    padding:8px 18px;
                    font-weight:600;
                }}

                QPushButton#capsuleButton:hover {{
                    background:{c["active"]};
                    border-color:{blue};
                }}

                QPushButton#capsuleButton:pressed {{
                    background:{c["icon"]};
                }}

                QPushButton#primaryButton:hover {{
                    background:#83baff;
                }}

                QToolButton#visualChoice {{
                    background:{c["tile"]};
                    border:2px solid transparent;
                    border-radius:12px;
                    padding:8px;
                    color:{c["fg"]};
                    font-family:"Segoe UI";
                    font-size:13px;
                }}

                QToolButton#visualChoice:hover {{
                    border-color:#8099b5;
                }}

                QToolButton#visualChoice:checked {{
                    border-color:{blue};
                }}

                QPushButton:focus {{
                    border:1px solid {blue};
                }}

                QPushButton#sideNav:focus {{
                    border:1px solid transparent;
                }}

                QPushButton#sideNav[keyboardFocus="true"] {{
                    border:1px dashed {blue};
                }}

                QPushButton:disabled,
                QPushButton#primaryButton:disabled,
                QPushButton#capsuleButton:disabled {{
                    color:{"#777a84" if dark else "#92959e"};
                    background:{"#303136" if dark else "#e7e8ec"};
                    border:1px solid {c["hover"]};
                }}

                QMessageBox {{
                    background:{c["bg"]};
                    color:{c["fg"]};
                }}

                QMessageBox QPushButton {{
                    background:{c["hover"]};
                    border-radius:8px;
                    padding:8px 16px;
                    min-width:60px;
                }}

                QScrollBar:vertical {{
                    background:transparent;
                    width:3px;
                }}

                QScrollBar::handle:vertical {{
                    background:#777980;
                    border-radius:2px;
                    min-height:24px;
                }}

                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {{
                    height:0;
                }}

                QScrollBar::add-page:vertical,
                QScrollBar::sub-page:vertical {{
                    background:transparent;
                }}
            """)

            for control, name in nav_buttons:
                control.setIcon(
                    make_icon(
                        name,
                        blue if control.isChecked()
                        else c["muted"]
                    )
                )

            for label, name in icon_labels:
                label.setPixmap(
                    make_icon(name, blue).pixmap(19, 19)
                )

            for control in dialog.findChildren(Switch):
                control.update()

        def refresh_nav_icons(index):
            for control, name in nav_buttons:
                control.setIcon(
                    make_icon(
                        name,
                        blue if navigation.id(control) == index
                        else colors["muted"]
                    )
                )

        navigation.button(0).setChecked(True)
        apply_settings_theme()
        stack.currentChanged.connect(refresh_nav_icons)
        stack.setCurrentIndex(0)

        Dialogs.prepare(dialog, tray)
        dialog.resize(680, 420)

        screen = tray.screen() or QApplication.primaryScreen()
        if screen is not None:
            geometry = dialog.frameGeometry()
            geometry.moveCenter(
                screen.availableGeometry().center()
            )
            dialog.move(geometry.topLeft())

        # Do not use Dialogs.execute here:
        # it restores the parent's old window flags.

        dialog.exec()

        current_top = bool(
            tray.windowFlags() &
            Qt.WindowType.WindowStaysOnTopHint
        )

        if pending["top"] != current_top:
            tray.pin()

        if pending["layout"] != tray.layout_style:
            tray.layout_style = pending["layout"]
            tray.build_layout()

        if pending["reset"]:
            if tray.collapsed:
                tray.build_layout()

            screen = (
                tray.screen() or QApplication.primaryScreen()
            )
            if screen is not None:
                area = screen.availableGeometry()
                geometry = tray.frameGeometry()

                x = area.x() + max(
                    0, (area.width() - geometry.width()) // 2
                )
                y = area.y() + 8

                tray.move(x, y)

        tray.save()

        if pending["exit"]:
            tray.exit_app()
