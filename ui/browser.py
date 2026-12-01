from core.security import safe_file
from ui.dialogs import Dialogs


def show_browser(tray):
    from PySide6.QtWidgets import QFileDialog

    dialog = QFileDialog(tray, "Add files to QuickTray")
    dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
    dialog.setOption(
        QFileDialog.Option.DontUseNativeDialog, False
    )

    if not Dialogs.execute(dialog, tray):
        return

    paths = dialog.selectedFiles()
    accepted = [path for path in paths if safe_file(path)]

    if not accepted:
        Dialogs.information(
            tray, "QuickTray",
            "No supported local files were selected."
        )
        return

    tray.receive_files(accepted)

    if len(accepted) != len(paths):
        Dialogs.information(
            tray, "QuickTray",
            "Unsupported files were skipped."
        )
