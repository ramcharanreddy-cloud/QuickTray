from ui.soft_surface_dialog import SoftSurfaceDialog

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFileDialog, QMessageBox


class Dialogs:

    StandardButton = QMessageBox.StandardButton

    @staticmethod
    def prepare(dialog, parent):
        dialog.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowSystemMenuHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowStaysOnTopHint
        )

        if isinstance(dialog, SoftSurfaceDialog):
            dialog.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)

        dialog.setWindowModality(
            Qt.WindowModality.ApplicationModal
        )

        dialog.setWindowOpacity(1.0)
        dialog.adjustSize()

        if parent is not None and parent.isVisible():
            center = parent.frameGeometry().center()
            geometry = dialog.frameGeometry()
            geometry.moveCenter(center)
            dialog.move(geometry.topLeft())

        def activate():
            dialog.raise_()
            dialog.activateWindow()

        QTimer.singleShot(0, activate)

    @staticmethod
    def message(parent, title, text, icon, buttons, default):
        dialog = SoftSurfaceDialog(parent, title, text, icon, buttons, default)

        Dialogs.prepare(dialog, parent)

        return Dialogs.execute(dialog, parent)

    @staticmethod
    def execute(dialog, parent):
        if isinstance(dialog, SoftSurfaceDialog):
            return dialog.exec()

        if parent is None:
            return dialog.exec()

        flags = parent.windowFlags()
        visible = parent.isVisible()
        geometry = parent.geometry()
        top = bool(flags & Qt.WindowType.WindowStaysOnTopHint)

        try:
            if top:
                parent.setWindowFlag(
                    Qt.WindowType.WindowStaysOnTopHint, False
                )
                parent.setGeometry(geometry)

                if visible:
                    parent.show()

            dialog.setWindowOpacity(1.0)
            return dialog.exec()

        finally:
            if top:
                parent.setWindowFlags(flags)
                parent.setGeometry(geometry)

                if visible:
                    parent.show()
                    parent.raise_()

    @staticmethod
    def question(parent, title, text):
        return Dialogs.message(
            parent, title, text,
            QMessageBox.Icon.Question,
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

    @staticmethod
    def warning(parent, title, text):
        return Dialogs.message(
            parent, title, text,
            QMessageBox.Icon.Warning,
            QMessageBox.StandardButton.Ok,
            QMessageBox.StandardButton.Ok
        )

    @staticmethod
    def information(parent, title, text):
        return Dialogs.message(
            parent, title, text,
            QMessageBox.Icon.Information,
            QMessageBox.StandardButton.Ok,
            QMessageBox.StandardButton.Ok
        )

    @staticmethod
    def critical(parent, title, text):
        return Dialogs.message(
            parent, title, text,
            QMessageBox.Icon.Critical,
            QMessageBox.StandardButton.Ok,
            QMessageBox.StandardButton.Ok
        )

    @staticmethod
    def getExistingDirectory(parent, title):
        dialog = QFileDialog(parent, title)
        dialog.setOption(
            QFileDialog.Option.DontUseNativeDialog, False
        )
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(
            QFileDialog.Option.ShowDirsOnly, True
        )

        if Dialogs.execute(dialog, parent):
            return dialog.selectedFiles()[0]

        return ""
