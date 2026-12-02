from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from ui.design import Material, palette
from ui.icons import toolbar_icon


class ThemeMixin:
    def set_tray_opacity(self, value):
        value = max(50, min(100, int(value)))

        self.settings.setValue("tray_opacity", value)

        if not self.collapsed and self.panel is not None:
            self.panel.update()

    def apply_theme(self):
        dark=self.theme=='dark' or (self.theme=='system' and QApplication.palette().color(QPalette.ColorRole.Window).lightness()<128)
        self.dark=dark
        colors = palette(dark)
        rgb = tuple(
            int(colors.surface[i:i+2], 16)
            for i in (1, 3, 5)
        )
        opacity = self.settings.value(
            "tray_opacity", 90, type=int
        )

        opacity = max(50, min(100, opacity))
        alpha = round(255 * opacity / 100)

        bg = f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha})"
        fg = colors.foreground
        muted = colors.muted
        border = colors.border
        card = colors.card
        hover = colors.hover
        selected = colors.selected
        menu = colors.menu
        self.setStyleSheet(f"""
            QWidget#panel {{background:{bg}; border:1px solid {border}; border-radius:12px;}}
            QWidget#pill {{background:transparent; border:0; border-radius:17px;}}
            QWidget#pill QLabel {{background:transparent; border:0;}}
            QWidget#pill QPushButton {{background:transparent; border:0;}}
            QWidget#pill QPushButton:hover {{background:{hover}; border-radius:12px;}}
            QLabel#handle, QFrame#separator {{background:{border}; border-radius:2px;}}
            QLabel {{color:{fg}; font-family:'Segoe UI'; font-size:12px;}}
            QLabel#brand {{font-size:13px; font-weight:600;}}
            QLabel#muted {{color:{muted}; font-size:12px;}}
            QPushButton {{background:{card}; color:{fg}; border:0; border-radius:6px; font-size:17px;}}
            QPushButton:hover {{background:{hover};}}
            QPushButton:pressed {{background:{selected};}}
            QPushButton#navTab,
            QWidget#pill QPushButton#navTab {{
                background:transparent;
                color:{muted};
                font-family:'Segoe UI';
                font-size:12px;
                border:1px solid transparent;
                border-radius:5px;
                padding:0px;
            }}
            QPushButton#navTab:hover,
            QWidget#pill QPushButton#navTab:hover {{
                background:{hover};
                color:{fg};
                border-radius:5px;
            }}
            QPushButton#navTab:checked,
            QWidget#pill QPushButton#navTab:checked {{
                background:transparent;
                color:{fg};
                border-radius:5px;
            }}
            QPushButton#navTab:focus {{
                border:1px solid {border};
            }}
            QPushButton:disabled {{
                color:{muted};
            }}
            QWidget#fluidNavigation QPushButton#navTab {{
                background:transparent;
                font-family:'Segoe UI Variable','Segoe UI';
                font-size:12px;
                font-weight:400;
                border-radius:7px;
            }}
            QWidget#fluidNavigation QPushButton#navTab:checked {{
                background:transparent;
                font-weight:600;
                color:{fg};
            }}
            QWidget#fluidNavigation QPushButton#navTab:hover,
            QWidget#fluidNavigation QPushButton#navTab:pressed,
            QWidget#fluidNavigation QPushButton#navTab:checked:hover,
            QWidget#fluidNavigation QPushButton#navTab:checked:pressed {{
                background:transparent;
                color:{fg};
            }}
            QFrame#toolbarDivider {{
                background:rgba(128,128,128,31);
                border:0;
            }}
            QLineEdit#clipboardSearch {{
                background:{hover};
                color:{fg};
                border:1px solid {border};
                border-radius:7px;
                padding:2px 7px;
                font-family:'Segoe UI';
                font-size:12px;
                selection-background-color:{selected};
            }}
            QLineEdit#clipboardSearch:focus {{
                border-color:{border};
            }}
            QListWidget#clipboardList::item {{
                padding:2px 5px;
                border-radius:4px;
            }}
            QPushButton#exitButton:hover {{background:{Material.EXIT_HOVER}; color:white;}}
            QListWidget {{background:transparent; border:0; outline:0; color:{fg}; font-family:'Segoe UI'; font-size:12px;}}
            QListWidget::item {{background:{card}; border:1px solid transparent; border-radius:6px; padding:4px;}}
            QListWidget::item:hover {{background:{hover}; border:1px solid #66676b;}}
            QListWidget::item:selected {{background:{selected}; border:1px solid #77787c; color:{fg};}}
            QScrollBar:vertical {{background:transparent; width:3px;}}
            QScrollBar::handle:vertical {{background:{border}; border-radius:2px; min-height:25px;}}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0;}}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{background:transparent;}}
            QScrollBar:horizontal {{background:transparent; height:3px; margin:0 3px;}}
            QScrollBar::handle:horizontal {{background:{border}; border-radius:3px; min-width:28px;}}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{width:0;}}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{background:transparent;}}
            QMenu {{background:{menu}; color:{fg}; border:1px solid {border}; padding:5px;}}
            QMenu::item {{padding:7px 20px; border-radius:5px;}}
            QMenu::separator {{
                height:1px;
                background:{border};
                margin:4px 7px;
            }}
            QMenu::item:selected {{background:{selected};}}
            QToolTip {{background:{menu}; color:{fg}; border:1px solid {border}; padding:5px;}}
        """)

        self.icon_color=fg
        for name,button in self.buttons.items(): button.setIcon(toolbar_icon(name,fg))
        toolbar = getattr(
            self, "adaptive_toolbar", None
        )

        if toolbar is not None and toolbar.mode == 2:
            for index, button in enumerate(
                self.nav_buttons
            ):
                button.setIcon(
                    toolbar_icon(
                        ("nav_files", "nav_clipboard")[index],
                        fg
                    )
                )

        if hasattr(self, "clipboard_search_button"):
            self.clipboard_search_button.setIcon(
                toolbar_icon("search", muted)
            )

        if hasattr(self, "clipboard_pause"):
            self.clipboard_pause.setIcon(
                toolbar_icon(
                    "resume" if self.clipboard_history.paused
                    else "pause",
                    muted
                )
            )

        if hasattr(self, "clipboard_clear"):
            self.clipboard_clear.setIcon(
                toolbar_icon("remove", muted)
            )

        self.sync_stack_button()
        self.files.viewport().update()

