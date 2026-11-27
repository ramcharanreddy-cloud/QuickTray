# Source availability and library replacement — draft

QuickTray application source: https://github.com/ramcharanreddy-cloud/QuickTray

Build: Python 3.14.6, PySide6/Shiboken6/Qt 6.12.0, PyInstaller 6.22.3. Run `python -m PyInstaller --noconfirm --clean QuickTray.spec` from the matching source checkout.

## Corresponding library source

Upstream starting points (not verified exact corresponding source downloads):
- https://download.qt.io/archive/qt/
- https://code.qt.io/cgit/pyside/pyside-setup.git/

Before publishing binaries, identify the exact corresponding source for the distributed LGPL libraries, including any patches and required build scripts, and provide equivalent download access alongside the binary under the applicable licence. Replace this draft section with verified links or release assets. Keep the matching application source and spec available as well.

## Library replacement

Extract the portable ZIP, exit QuickTray and back up the extracted folder. Qt and PySide6 libraries and plugins are separate files under `_internal/PySide6`; Shiboken6 files are under `_internal/shiboken6`. Replace relevant files with compatible modified builds (matching architecture, ABI and dependencies), then launch QuickTray.exe. If needed, rebuild from the application source using the modified compatible libraries. QuickTray's licence does not restrict modification of these libraries or reverse engineering for debugging such modifications. Compatibility of arbitrary modified libraries is not guaranteed.
