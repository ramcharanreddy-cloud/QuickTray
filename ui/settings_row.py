"""QuickTray responsive settings row component."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QBoxLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.design import Geometry


class SettingsRow(QWidget):
    def __init__(self, icon, title, description, control, icon_labels):
        super().__init__()

        self.setObjectName("settingsRow")
        self.setMinimumHeight(
            Geometry.SETTINGS_ROW_HEIGHT
        )

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(12)

        image = QLabel()
        image.setObjectName("tileIcon")
        image.setFixedSize(20, 20)
        image.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        icon_labels.append((image, icon))

        outer.addWidget(
            image, 0,
            Qt.AlignmentFlag.AlignTop
        )

        self.body = QBoxLayout(
            QBoxLayout.Direction.LeftToRight
        )
        self.body.setSpacing(12)

        text = QWidget()
        text.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        labels = QVBoxLayout(text)
        labels.setContentsMargins(0, 0, 0, 0)
        labels.setSpacing(4)

        title_label = QLabel(title)
        title_label.setObjectName("settingTitle")
        title_label.setWordWrap(True)
        labels.addWidget(title_label)

        if description:
            desc = QLabel(description)
            desc.setObjectName(
                "settingDescription"
            )
            desc.setWordWrap(True)
            labels.addWidget(desc)

        self.control = control
        self.body.addWidget(text, 1)
        self.body.addWidget(
            control, 0,
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        outer.addLayout(self.body, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        required = max(
            300,
            self.control.sizeHint().width() + 220
        )

        direction = (
            QBoxLayout.Direction.TopToBottom
            if self.width() < required
            else QBoxLayout.Direction.LeftToRight
        )

        if self.body.direction() != direction:
            self.body.setDirection(direction)
