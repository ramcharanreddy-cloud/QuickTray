"""Stable release detection for QuickTray."""

import json
import re

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkRequest,
    QNetworkReply,
)

APP_VERSION = "1.1.1"

REPOSITORY = "https://github.com/ramcharanreddy-cloud/QuickTray"
RELEASES_URL = REPOSITORY + "/releases"
SOURCE_ASSET_NAME = "QuickTray-Source.zip"

API_URL = (
    "https://api.github.com/repos/"
    "ramcharanreddy-cloud/QuickTray/releases/latest"
)


def parse_version(value):
    match = re.fullmatch(
        r"v?(\d+)\.(\d+)\.(\d+)", value
    )
    if not match:
        return None
    return tuple(map(int, match.groups()))


def evaluate_release(data):
    if data.get("draft") or data.get("prerelease"):
        return "invalid", "", ""

    tag = data.get("tag_name", "")
    if not isinstance(tag, str):
        return "invalid", "", ""

    version = parse_version(tag)

    if version is None:
        return "invalid", "", ""

    if version > parse_version(APP_VERSION):
        assets = data.get("assets", [])

        if not isinstance(assets, list):
            return "invalid", "", ""

        has_source = any(
            isinstance(asset, dict)
            and asset.get("name") == SOURCE_ASSET_NAME
            and asset.get("state") == "uploaded"
            and isinstance(asset.get("size"), int)
            and asset["size"] > 0
            for asset in assets
        )

        if not has_source:
            return "no_source", tag, ""

        return (
            "available",
            tag,
            RELEASES_URL + "/tag/" + tag,
        )

    return "current", tag, ""


class UpdateService(QObject):
    started = Signal()
    completed = Signal(str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.manager = QNetworkAccessManager(self)
        self.reply = None
        self.last_result = None

        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(10000)
        self.timeout.timeout.connect(self.abort)

    @property
    def busy(self):
        return self.reply is not None

    def check(self):
        if self.busy:
            return

        request = QNetworkRequest(QUrl(API_URL))
        request.setRawHeader(
            b"Accept", b"application/vnd.github+json"
        )
        request.setRawHeader(
            b"User-Agent", b"QuickTray"
        )

        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )

        self.reply = self.manager.get(request)
        self.reply.finished.connect(self.finish)
        self.timeout.start()
        self.started.emit()

    def abort(self):
        if self.reply is not None:
            self.reply.abort()

    def finish(self):
        reply = self.reply
        if reply is None:
            return

        self.timeout.stop()
        self.reply = None

        try:
            status = reply.attribute(
                QNetworkRequest.Attribute.HttpStatusCodeAttribute
            )

            if status == 404:
                result = ("no_release", "", "")

            elif status == 429 or (
                status == 403 and (
                    bytes(reply.rawHeader(b"X-RateLimit-Remaining")) == b"0"
                    or bool(reply.rawHeader(b"Retry-After"))
                )
            ):
                result = ("rate_limited", "", "")

            elif status == 403:
                result = ("forbidden", "", "")

            elif (
                reply.error()
                != QNetworkReply.NetworkError.NoError
                or status != 200
            ):
                result = ("error", "", "")

            else:
                data = json.loads(bytes(reply.readAll()))

                if not isinstance(data, dict):
                    result = ("invalid", "", "")
                else:
                    result = evaluate_release(data)

        except (ValueError, TypeError, OverflowError):
            result = ("invalid", "", "")

        finally:
            reply.deleteLater()

        self.last_result = result
        self.completed.emit(*result)
