
import sys
import ctypes
import atexit
import logging

from ctypes import wintypes

from PySide6.QtCore import QTimer, QAbstractNativeEventFilter
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from core.updates import UpdateService
from ui.window import Tray
from ui.icons import logo
from ui.dialogs import Dialogs


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Application icon
    app.setWindowIcon(logo())

    # Session-local mutex for single-instance protection.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    kernel.CreateMutexW.argtypes = [
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.LPCWSTR,
    ]
    kernel.CreateMutexW.restype = wintypes.HANDLE

    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL

    ctypes.set_last_error(0)

    mutex = kernel.CreateMutexW(
        None,
        False,
        r"Local\QuickTray.Application.v7",
    )

    error = ctypes.get_last_error()

    if not mutex:
        Dialogs.critical(
            None,
            "QuickTray",
            "Unable to acquire application lock.",
        )
        sys.exit(1)

    # Prevent multiple QuickTray instances.
    if error == 183:
        logging.info("QuickTray already running; duplicate launch ignored")
        kernel.CloseHandle(mutex)

        if "--hidden" not in sys.argv:
            Dialogs.information(
                None,
                "QuickTray",
                "Already running. Press Ctrl+Shift+Space "
                "or use the tray icon.",
            )

        sys.exit(0)

    atexit.register(kernel.CloseHandle, mutex)

    # Limit image decoding memory allocation.
    QImageReader.setAllocationLimit(64)

    # Initialize the main QuickTray window.
    tray = Tray()
    tray.update_service = UpdateService(tray)

    # Windows system tray integration.
    system = QSystemTrayIcon(logo(), app)

    menu = QMenu()
    toggle = menu.addAction("Show / hide QuickTray")
    quit_action = menu.addAction("Exit QuickTray")

    def flip():
        if tray.files.dragging:
            return

        if tray.isVisible() and not tray.hiding:
            tray.hide_animated()
        else:
            tray.show_animated()

    toggle.triggered.connect(flip)
    quit_action.triggered.connect(tray.exit_app)

    system.setContextMenu(menu)
    system.setToolTip("QuickTray — Ctrl+Shift+Space")

    # Handle system tray icon clicks.
    def on_tray_activated(reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            flip()

    system.activated.connect(on_tray_activated)
    system.show()
    logging.info(
        "System tray available=%s; icon valid=%s",
        QSystemTrayIcon.isSystemTrayAvailable(),
        not system.icon().isNull(),
    )

    # Windows global hotkey event handler.
    class HotkeyFilter(QAbstractNativeEventFilter):
        def nativeEventFilter(self, eventType, message):
            if bytes(eventType) in (
                b"windows_generic_MSG",
                b"windows_dispatcher_MSG",
            ):
                msg = wintypes.MSG.from_address(int(message))

                if msg.message == 0x0312 and msg.wParam == 1:
                    QTimer.singleShot(0, flip)
                    return True, 0

            return False, 0

    user32 = ctypes.WinDLL("user32", use_last_error=True)

    user32.RegisterHotKey.argtypes = [
        wintypes.HWND,
        ctypes.c_int,
        wintypes.UINT,
        wintypes.UINT,
    ]
    user32.RegisterHotKey.restype = wintypes.BOOL

    user32.UnregisterHotKey.argtypes = [
        wintypes.HWND,
        ctypes.c_int,
    ]
    user32.UnregisterHotKey.restype = wintypes.BOOL

    hotkey_filter = HotkeyFilter()
    app.installNativeEventFilter(hotkey_filter)

    MOD_NOREPEAT = 0x4000
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    VK_SPACE = 0x20
    HOTKEY_ID = 1

    registered = user32.RegisterHotKey(
        None,
        HOTKEY_ID,
        MOD_NOREPEAT | MOD_CONTROL | MOD_SHIFT,
        VK_SPACE,
    )

    if registered:
        app.aboutToQuit.connect(
            lambda: user32.UnregisterHotKey(None, HOTKEY_ID)
        )
    else:
        Dialogs.warning(
            tray,
            "QuickTray",
            "Ctrl+Shift+Space could not be registered. "
            "Close older QuickTray instances or use "
            "the system tray menu.",
        )

    # Application shutdown and resource cleanup.
    def cleanup():
        tray.update_service.abort()
        tray.timer.stop()

        tray.scan_thread.quit()
        tray.scan_thread.wait()

        tray.animation.stop()
        tray.save()

        system.hide()
        app.removeNativeEventFilter(hotkey_filter)

    app.aboutToQuit.connect(cleanup)

    # Respect hidden startup mode.
    if "--hidden" not in sys.argv:
        tray.show_animated()

    logging.info(
        "QuickTray initialization completed; hidden=%s; hotkey=%s",
        "--hidden" in sys.argv,
        bool(registered),
    )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()