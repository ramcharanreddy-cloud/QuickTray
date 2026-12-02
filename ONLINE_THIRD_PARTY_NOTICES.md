# Third-party notices

QuickTray application code is distributed under the MIT licence.

## Online installation

The online installer downloads the following dependencies
directly from their upstream distribution services.

| Component | Version | Licence |
|---|---|---|
| Python | 3.14.6 | PSF and applicable third-party terms |
| PySide6 Essentials | 6.12.0 | LGPLv3 option and applicable third-party terms |
| Shiboken6 | 6.12.0 | LGPLv3 option |
| Qt libraries | 6.12.0 | Applicable LGPLv3 and third-party terms |

Downloaded components retain their respective licences.

The installer verifies downloaded archives against pinned
SHA-256 checksums.

Python and Qt binaries are not embedded in the online
installer executable.

## Upstream sources

- https://www.python.org/
- https://pypi.org/project/PySide6-Essentials/
- https://pypi.org/project/shiboken6/
- https://download.qt.io/archive/qt/
- https://code.qt.io/cgit/pyside/pyside-setup.git/

## Library replacement

QuickTray uses a private Python runtime and dynamically
loaded Qt libraries. Users may replace these libraries
with compatible modified versions.

No commercial Qt licence is asserted.
