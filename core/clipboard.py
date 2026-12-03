
import hashlib
import time

from PySide6.QtCore import QBuffer, QIODevice, QObject, QTimer, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication


class ClipboardHistory(QObject):
    updated = Signal()
    entry_added = Signal(str)
    MAX_ITEMS = 50
    MAX_PINNED = 10
    MAX_BYTES = 32 * 1024 * 1024
    MAX_TEXT = 100000
    MAX_IMAGE_BYTES = 32 * 1024 * 1024

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        self.entries = []
        self.paused = False
        self.restoring = False

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.capture)

        self.clipboard.dataChanged.connect(self.changed)

    def changed(self):
        if not self.paused and not self.restoring:
            self.timer.start()

    def capture(self):
        if self.paused or self.restoring:
            return

        mime = self.clipboard.mimeData()
        if mime is None:
            return

        # Respect clipboard privacy markers.
        formats = {str(fmt).lower() for fmt in mime.formats()}

        if any(
            marker in fmt
            for fmt in formats
            for marker in (
                "concealedtype",
                "excludefromclipboardhistory",
                "excludefrommonitoring",
            )
        ):
            return

        for fmt in mime.formats():
            if "canincludeinclipboardhistory" in str(fmt).lower():
                if bytes(mime.data(fmt)) == b"\x00\x00\x00\x00":
                    return
        if mime.hasUrls() and any(
            url.isLocalFile() for url in mime.urls()
        ):
            return

        if mime.hasImage():
            image = self.clipboard.image()

            if image.isNull():
                return

            if image.sizeInBytes() > self.MAX_IMAGE_BYTES:
                return

            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)

            if not image.save(buffer, "PNG"):
                return

            data = bytes(buffer.data())
            if len(data) > self.MAX_BYTES:
                return
            kind = "image"

        elif mime.hasText():
            text = mime.text()

            if not text.strip() or len(text) > self.MAX_TEXT:
                return

            data = text.encode("utf-8")
            kind = "text"

        else:
            return

        key = hashlib.sha256(
            kind.encode("utf-8") + data
        ).hexdigest()

        existing = next(
            (e for e in self.entries if e["key"] == key),
            None
        )

        pinned = existing.get("pinned", False) if existing else False

        self.entries = [
            e for e in self.entries if e["key"] != key
        ]

        self.entries.insert(0, {
            "kind": kind,
            "data": data,
            "key": key,
            "pinned": pinned,
            "timestamp": time.time()
        })

        self.sort_entries()

        while (
            len(self.entries) > self.MAX_ITEMS
            or sum(len(e["data"]) for e in self.entries)
            > self.MAX_BYTES
        ):
            index = next(
                (
                    i for i in range(len(self.entries)-1, -1, -1)
                    if not self.entries[i].get("pinned", False)
                ),
                None
            )

            if index is None:
                break

            self.entries.pop(index)

        self.updated.emit()

        if existing is None and any(
            e["key"] == key for e in self.entries
        ):
            self.entry_added.emit(key)

    def sort_entries(self):
        self.entries.sort(
            key=lambda e: not e.get("pinned", False)
        )

    def toggle_pin(self, key):
        for entry in self.entries:
            if entry["key"] != key:
                continue

            if not entry.get("pinned", False):
                count = sum(
                    e.get("pinned", False)
                    for e in self.entries
                )

                if count >= self.MAX_PINNED:
                    return False

            entry["pinned"] = not entry.get("pinned", False)
            self.sort_entries()
            self.updated.emit()
            return True

        return False

    def delete_entry(self, key):
        self.entries = [
            e for e in self.entries if e["key"] != key
        ]
        self.updated.emit()

    def restore(self, entry):
        self.timer.stop()
        self.restoring = True

        try:
            if entry["kind"] == "text":
                self.clipboard.setText(
                    entry["data"].decode("utf-8")
                )
            else:
                image = QImage.fromData(entry["data"], "PNG")
                if not image.isNull():
                    self.clipboard.setImage(image)
        finally:
            self.restoring = False

    def toggle_pause(self):
        self.paused = not self.paused
        self.timer.stop()
        self.updated.emit()

    def clear(self):
        self.timer.stop()
        self.entries.clear()
        self.updated.emit()
