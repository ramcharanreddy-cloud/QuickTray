# Source availability and library replacement

## QuickTray source

https://github.com/ramcharanreddy-cloud/QuickTray

Build environment:

- Python 3.14.6
- PySide6, Shiboken6 and Qt 6.12.0
- PyInstaller 6.22.3

Build from the matching application source checkout:

    python -m PyInstaller --noconfirm --clean QuickTray.spec

## Library source archives

Version-matched upstream archives have been collected:

- qtbase-everywhere-src-6.12.0.tar.xz
- qtsvg-everywhere-src-6.12.0.tar.xz
- qtimageformats-everywhere-src-6.12.0.tar.xz
- pyside-setup-everywhere-src-6.12.0.tar.xz

Upstream repositories:

- https://download.qt.io/archive/qt/
- https://code.qt.io/cgit/pyside/pyside-setup.git/

Before binary publication, verify exact source correspondence,
including applicable patches and build scripts, and provide
equivalent source download access alongside the binary.

## Library replacement

Exit QuickTray before replacing libraries.

The default installation directory is:

    %LOCALAPPDATA%/Programs/QuickTray

Qt and PySide6 libraries are under _internal/PySide6.
Shiboken6 libraries are under _internal/shiboken6.

Back up the installation and replace the relevant libraries
with compatible modified builds matching the architecture,
ABI and dependencies.

QuickTray may also be rebuilt using compatible modified libraries.

QuickTray's licence does not restrict modification of these
libraries or reverse engineering for debugging such modifications.

Compatibility with arbitrary modified libraries is not guaranteed.
