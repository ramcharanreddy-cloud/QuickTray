import subprocess
import sys
import winreg
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from ui.dialogs import Dialogs


class SettingsMixin:
    def save(self):
        self.settings.setValue('geometry_v9',self.expanded_geometry if self.collapsed else self.saveGeometry()); self.settings.setValue('layout_style',self.layout_style); self.settings.setValue('always_on_top',bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)); self.settings.setValue('favourites',self.favourites); self.settings.setValue('auto_hide',self.auto_hide); self.settings.sync()



    def options(self):
        from PySide6.QtCore import QRectF, QSize, Qt
        from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap
        from PySide6.QtWidgets import (
            QApplication,
            QButtonGroup,
            QFrame,
            QGridLayout,
            QHBoxLayout,
            QLabel,
            QScrollArea,
            QVBoxLayout,
            QWidget,
        )

        from ui.icons import logo, toolbar_icon

        tray = self
        def settings_accent():
            dark = (
                tray.theme == "dark" or
                (
                    tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            return "#9980f6" if dark else "#5842e1"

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

        def startup_command():
            if getattr(sys, "frozen", False):
                exe = Path(sys.executable).resolve()
                if not exe.is_file():
                    raise FileNotFoundError(str(exe))
                return subprocess.list2cmdline(
                    [str(exe), "--hidden"]
                )

            exe = Path(sys.executable).with_name("pythonw.exe").resolve()
            script = Path(__file__).resolve().parent.parent / "quicktray.py"

            if not exe.is_file() or not script.is_file():
                raise FileNotFoundError(
                    "QuickTray startup files are missing."
                )

            return subprocess.list2cmdline(
                [str(exe), str(script), "--hidden"]
            )

        def startup_blocked():
            approval_path = (
                r"Software\Microsoft\Windows\CurrentVersion"
                r"\Explorer\StartupApproved\Run"
            )
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, approval_path
                ) as key:
                    value, kind = winreg.QueryValueEx(
                        key, "QuickTray"
                    )
                    return (
                        kind == winreg.REG_BINARY
                        and len(value) >= 4
                        and int.from_bytes(value[:4], "little") in (3, 7)
                    )
            except OSError:
                return False

        def startup_enabled():
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    command, _ = winreg.QueryValueEx(
                        key, "QuickTray"
                    )
                    return (
                        command == startup_command()
                        and not startup_blocked()
                    )
            except OSError:
                return False

        from ui.design import Timing
        from ui.motion import MotionChannel, reduced_motion_enabled
        from ui.settings_dialog import SettingsDialog

        dialog = SettingsDialog(tray)
        dialog.setObjectName("settingsWindow")
        dialog.setWindowTitle("QuickTray Settings")
        dialog.setWindowIcon(logo())
        dialog.setMinimumSize(620, 400)

        colors = {}

        from ui.settings_controls import OpacitySlider, SettingsButton, Switch

        def make_icon(name, color):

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

        from ui.design import Geometry, Spacing

        root = QHBoxLayout(dialog)
        root.setContentsMargins(16, 16, 18, 16)
        root.setSpacing(20)

        sidebar = QWidget()
        sidebar.setFixedWidth(
            Geometry.SETTINGS_SIDEBAR
        )
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(
            Spacing.CONTENT,
            Spacing.CONTENT,
            Spacing.CONTENT,
            Spacing.CONTENT
        )
        side.setSpacing(Spacing.CONTROL)

        heading = QLabel("Settings")
        heading.setObjectName("sideTitle")
        side.addWidget(heading)
        side.addSpacing(8)

        root.addWidget(sidebar)


        from ui.settings_stack import AnimatedSettingsStack

        stack = AnimatedSettingsStack(dialog)
        root.addWidget(stack, 1)

        nav_buttons = []
        icon_labels = []
        theme_buttons = {}
        layout_buttons = {}

        navigation = QButtonGroup(dialog)
        navigation.setExclusive(True)


        def button(
            text, callback, primary=False,
            destructive=False
        ):
            b = SettingsButton(tray, palette, text, primary)
            b.setProperty("destructive", destructive)
            b.clicked.connect(callback)
            return b

        from ui.design import palette

        selection_motion = MotionChannel(sidebar, 0.0)

        def repaint_navigation(*_):
            for control, _ in nav_buttons:
                control.update()

        selection_motion.changed.connect(repaint_navigation)

        def move_selection(index):
            selection_motion.set_reduced_motion(
                reduced_motion_enabled()
            )
            selection_motion.animate(
                float(index), Timing.STANDARD
            )

        from ui.settings_navigation import NavigationButton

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
            layout.setContentsMargins(16, 16, 16, 16)
            layout.setSpacing(8)

            label = QLabel(title)
            label.setObjectName("pageTitle")
            layout.addWidget(label)
            layout.addSpacing(12)

            scroll.setWidget(content)
            index = stack.addWidget(scroll)

            nav = NavigationButton(
                title, tray, palette, navigation,
                side, selection_motion
            )
            nav.setObjectName("sideNav")
            nav.setCheckable(True)
            nav.setFixedHeight(34)
            nav.setIconSize(
                QSize(Geometry.ICON_SIZE, Geometry.ICON_SIZE)
            )
            nav.setAccessibleName(title)
            nav.setToolTip(title)
            nav.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            navigation.addButton(nav, index)
            nav.clicked.connect(
                lambda checked=False, i=index:
                    stack.navigate(i)
            )
            nav_buttons.append((nav, name))
            side.addWidget(nav)

            return layout


        row_groups = {}

        from ui.settings_row import SettingsRow

        def tile(layout, icon, title, description, control):
            group = row_groups.get(layout)

            if group is None:
                frame = QFrame()
                frame.setObjectName("settingsGroup")

                group = QVBoxLayout(frame)
                group.setContentsMargins(0, 0, 0, 0)
                group.setSpacing(0)

                if layout.count() > 2:
                    layout.addSpacing(12)

                layout.addWidget(frame)
                row_groups[layout] = group

            else:
                separator = QFrame()
                separator.setObjectName(
                    "settingsSeparator"
                )
                separator.setFixedHeight(1)

                separator_layout = QHBoxLayout()
                separator_layout.setContentsMargins(
                    12, 0, 12, 0
                )
                separator_layout.addWidget(separator)
                group.addLayout(separator_layout)

            row = SettingsRow(
                icon, title, description,
                control, icon_labels
            )

            group.addWidget(row)
            return row

        def toggle(layout, icon, title, description,
                   checked, callback):
            control = Switch(tray, checked)
            control.setAccessibleName(title)
            control.toggled.connect(callback)
            tile(
                layout, icon, title, description, control
            )
            return control

        def confirm(title, text):
            return Dialogs.question(dialog, title, text) == QMessageBox.StandardButton.Yes

        def change_startup(enabled):
            try:
                with winreg.CreateKey(
                    winreg.HKEY_CURRENT_USER, keypath
                ) as key:
                    if enabled:
                        command = startup_command()
                        winreg.SetValueEx(
                            key, "QuickTray", 0,
                            winreg.REG_SZ, command
                        )
                        if startup_blocked():
                            raise OSError(
                                "Windows has disabled QuickTray startup. "
                                "Enable QuickTray in Windows Settings "
                                "> Apps > Startup."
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
                Dialogs.warning(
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

        from ui.settings_theme import ThemeCard


        def choice(text, kind, callback):
            b = ThemeCard(tray, palette, text, kind)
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
            ("system", "System"),
            ("light", "Light"),
            ("dark", "Dark")
        ):
            b = choice(
                label, key,
                lambda checked=False, k=key:
                    select_theme(k)
            )
            theme_group.addButton(b)
            b.setChecked(tray.theme == key)
            theme_buttons[key] = b
            column = ("system", "light", "dark").index(key)
            themes.addWidget(b, 0, column)

        for column in range(3):
            themes.setColumnStretch(column, 1)
            themes.setColumnMinimumWidth(column, 104)

        appearance.addLayout(themes)
        appearance.addSpacing(12)



        opacity_control = QWidget()

        opacity_layout = QHBoxLayout(opacity_control)

        opacity_layout.setContentsMargins(0, 0, 0, 0)
        opacity_layout.setSpacing(8)

        opacity_slider = OpacitySlider(tray, palette)

        opacity_slider.setValue(
            max(50, min(100, tray.settings.value(
                "tray_opacity", 90, type=int
            )))
        )

        opacity_value = QLabel(
            f"{opacity_slider.value()}%"
        )

        opacity_value.setObjectName("opacityValue")
        opacity_value.setFixedWidth(36)

        opacity_value.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        opacity_layout.addWidget(opacity_slider, 1)
        opacity_layout.addWidget(opacity_value)

        def change_opacity(value):
            opacity_value.setText(f"{value}%")
            tray.set_tray_opacity(value)

        opacity_slider.valueChanged.connect(
            change_opacity
        )

        opacity_slider.sliderReleased.connect(
            tray.settings.sync
        )

        section(appearance, "Material")

        tile(
            appearance,
            "appearance",
            "Tray opacity",
            "Adjust the transparency of the tray background.",
            opacity_control
        )

        appearance.addStretch()

        # POSITION

        position = page("Position", "position")

        docking = Switch(tray, False)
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
            button("Clear", clear_favourites, destructive=True)
        )

        tile(
            maintenance, "folder", "Custom watched folders",
            "Keep your actual files untouched",
            button("Remove", clear_folders, destructive=True)
        )

        tile(
            maintenance, "maintenance", "Clipboard history",
            "Remove all saved clipboard entries",
            button(
                "Clear history",
                lambda: tray.clear_clipboard_history(dialog),
                destructive=True
            )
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
            button("Exit", request_exit, destructive=True)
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
            make_icon("updates", settings_accent()).pixmap(36, 36)
        )
        update_layout.addWidget(update_icon)

        update_title = QLabel("QuickTray")
        update_title.setObjectName("heroTitle")
        update_title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_title)

        import webbrowser
        from core.updates import APP_VERSION, RELEASES_URL

        service = tray.update_service

        installed_version = QLabel(f"Installed version: v{APP_VERSION}")
        installed_version.setObjectName("settingDescription")
        installed_version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        update_layout.addWidget(installed_version)

        update_status = QLabel("Check for a newer version")
        update_status.setWordWrap(True)
        update_status.setObjectName("settingDescription")
        update_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        update_layout.addWidget(update_status)

        def check_updates():
            service.check()

        check = button(
            "Check for updates", check_updates, True
        )
        update_layout.addWidget(
            check, 0, Qt.AlignmentFlag.AlignHCenter
        )

        updates.addWidget(update_card)

        download = button(
            "Open release page",
            lambda: webbrowser.open(service.last_result[2])
            if service.last_result
            and service.last_result[0] == "available"
            else None
        )
        update_layout.addWidget(
            download, 0, Qt.AlignmentFlag.AlignHCenter
        )
        download.hide()

        release_notes = button(
            "View", lambda: webbrowser.open(RELEASES_URL)
        )

        tile(
            updates, "about", "Release notes",
            "View releases on GitHub",
            release_notes
        )

        def refresh_update_ui():
            check.setEnabled(not service.busy)

            if service.busy:
                update_status.setText("Checking for updates...")
                download.hide()
                return

            result = service.last_result

            if result is None:
                return

            state, version, url = result

            messages = {
                "available": (
                    f"Update available: {version}. Download "
                    "QuickTray-Source.zip and run Build.bat to build locally."
                ),
                "current": f"You are up to date (v{APP_VERSION})",
                "no_release": "No stable release published yet",
                "rate_limited": "Request limit reached. Try again later.",
                "forbidden": "GitHub denied the request. Try again later.",
                "no_source": "No source archive available for this release",
                "error": "Unable to check. Try again later.",
                "invalid": "No compatible stable release found",
            }

            update_status.setText(
                messages.get(state, "Unable to check for updates")
            )
            download.setVisible(state == "available")

        def on_update_completed(*args):
            refresh_update_ui()

        service.started.connect(refresh_update_ui)
        service.completed.connect(on_update_completed)

        def disconnect_update_ui(*args):
            service.started.disconnect(refresh_update_ui)
            service.completed.disconnect(on_update_completed)

        dialog.finished.connect(disconnect_update_ui)

        refresh_update_ui()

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

        app_version = QLabel(f"v{APP_VERSION}")
        app_version.setObjectName("settingDescription")
        app_version.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        about_layout.addWidget(app_version)

        about.addWidget(about_card)

        def open_about_resource(relative_path):
            import os

            if getattr(sys, "frozen", False):
                root = Path(sys.executable).resolve().parent
            else:
                root = Path(__file__).resolve().parent.parent

            target = root / relative_path

            try:
                if not target.is_file():
                    raise FileNotFoundError(str(target))
                os.startfile(str(target))
            except OSError as error:
                QMessageBox.warning(
                    dialog,
                    "QuickTray",
                    f"Unable to open document: {error}"
                )

        def open_repository():
            import webbrowser

            webbrowser.open(
                "https://github.com/ramcharanreddy-cloud/QuickTray"
            )

        tile(
            about, "github", "GitHub repository",
            "Source code and project information",
            button("View", open_repository)
        )

        tile(
            about, "licence", "Open-source licences",
            "Uses Qt and PySide6 under LGPLv3",
            button(
                "View",
                lambda: open_about_resource(
                    "licenses/LGPL-3.0.txt"
                )
            )
        )

        tile(
            about, "licence", "GPLv3 licence",
            "Accompanying GNU General Public License",
            button(
                "View",
                lambda: open_about_resource(
                    "licenses/GPL-3.0.txt"
                )
            )
        )

        tile(
            about, "licence", "Library source and replacement",
            "Your rights to modify and replace LGPL libraries",
            button(
                "View",
                lambda: open_about_resource("SOURCE_CODE.md")
            )
        )

        tile(
            about, "licence", "Third-party notices",
            "Dependency licences and acknowledgements",
            button(
                "View",
                lambda: open_about_resource(
                    "THIRD_PARTY_NOTICES.md"
                )
            )
        )

        about.addStretch()

        side.addStretch()

        # THEME

        def apply_settings_theme():
            update_icon.setPixmap(
                make_icon(
                    "updates", settings_accent()
                ).pixmap(36, 36)
            )

            dark = (
                tray.theme == "dark" or
                (
                    tray.theme == "system" and
                    QApplication.palette().color(
                        QPalette.ColorRole.Window
                    ).lightness() < 128
                )
            )

            tokens = palette(dark)

            colors.update(
                bg=tokens.surface,
                tile=tokens.card,
                fg=tokens.foreground,
                muted=tokens.muted,
                hover=tokens.hover,
                border=tokens.border,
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
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    border:0;
                }}

                QScrollBar:vertical {{
                    background:transparent;
                    width:4px;
                    margin:0;
                    border:0;
                }}

                QScrollBar::handle:vertical {{
                    background:{c["border"]};
                    min-height:24px;
                    border-radius:2px;
                }}

                QScrollBar::handle:vertical:hover {{
                    background:{c["muted"]};
                }}

                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {{
                    height:0;
                    background:transparent;
                    border:0;
                }}

                QScrollBar::add-page:vertical,
                QScrollBar::sub-page:vertical {{
                    background:transparent;
                }}

                QLabel#sideTitle {{
                    font-size:18px;
                    font-weight:600;
                    padding-left:4px;
                }}

                QLabel#pageTitle {{
                    font-size:18px;
                    font-weight:600;
                }}

                QLabel#heroTitle {{
                    font-size:18px;
                    font-weight:600;
                }}

                QLabel#sectionTitle {{
                    font-size:11px;
                    font-weight:600;
                    padding:0;
                }}

                QLabel#settingTitle {{
                    font-size:12px;
                    font-weight:500;
                }}

                QLabel#settingDescription {{
                    color:{c["muted"]};
                    font-size:11px;
                    font-weight:400;
                }}

                QFrame#settingTile,
                QFrame#settingsGroup {{
                    background:{c["tile"]};
                    border:0;
                    border-radius:8px;
                }}

                QWidget#settingsRow {{
                    background:transparent;
                    border:0;
                }}

                QFrame#settingsSeparator {{
                    background:{"rgba(255,255,255,31)" if dark else "rgba(0,0,0,31)"};
                    border:0;
                }}

                QLabel#tileIcon {{
                    background:transparent;
                    border:0;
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
                    border-radius:7px;
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    font-weight:400;
                    text-align:left;
                    padding:0 6px;
                }}

                QPushButton#sideNav:hover {{
                    background:{c["hover"]};
                    color:{c["fg"]};
                }}

                QPushButton#sideNav:checked {{
                    background:{"#48494d" if dark else "#d4dce8"};
                    color:{c["fg"]};
                    font-weight:600;
                }}

                QPushButton#capsuleButton,
                QPushButton#primaryButton {{
                    background:transparent;
                    border:1px solid transparent;
                    border-radius:7px;
                    padding:0 12px;
                    font-family:"Segoe UI Variable","Segoe UI";
                    font-size:12px;
                    font-weight:500;
                }}

                QSlider#opacitySlider {{
                    background:transparent;
                    border:0;
                    padding:0;
                }}

                QSlider#opacitySlider::groove:horizontal {{
                    background:transparent;
                    height:9px;
                    border:0;
                }}

                QSlider#opacitySlider::handle:horizontal {{
                    background:transparent;
                    border:0;
                    width:24px;
                    margin:-8px 0;
                }}

                QLabel#opacityValue {{
                    font-size:12px;
                    font-weight:500;
                }}

                QToolButton#visualChoice {{
                    background:transparent;
                    border:0;
                    padding:0;
                }}

                QPushButton:focus {{
                    border:1px solid {settings_accent()};
                }}

                QPushButton#sideNav:focus {{
                    border:1px solid transparent;
                }}

                QPushButton#sideNav[keyboardFocus="true"] {{
                    border:2px solid {settings_accent()};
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
                        settings_accent() if control.isChecked()
                        else c["muted"]
                    )
                )

            for label, name in icon_labels:
                label.setPixmap(
                    make_icon(name, c["muted"]).pixmap(16, 16)
                )

            for control in dialog.findChildren(Switch):
                control.update()

        def refresh_nav_icons(index):
            for control, name in nav_buttons:
                control.setIcon(
                    make_icon(
                        name,
                        settings_accent() if navigation.id(control) == index
                        else colors["muted"]
                    )
                )

        navigation.button(0).setChecked(True)
        apply_settings_theme()
        stack.currentChanged.connect(refresh_nav_icons)
        stack.currentChanged.connect(move_selection)

        selection_motion.jump(
            float(stack.currentIndex())
        )

        for control, _ in nav_buttons:
            control.label_motion.jump(
                float(control.isChecked())
            )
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

        dialog.prepare_entrance()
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
