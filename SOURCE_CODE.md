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
- qttranslations-everywhere-src-6.12.0.tar.xz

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

## Windows runtime prerequisite

QuickTray requires the Microsoft Visual C++ v14 x64
Redistributable to be installed separately.

Official Microsoft download information:
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

The installer excludes Microsoft runtime and Windows
API-set DLLs and relies on the installed system runtime.

## Upstream binding source confirmation

Qt for Python maintainers confirmed in PYSIDE-3485
that the 6.12.0 wheels were built from tag v6.12.0.

Functionally compatible replacement binding libraries
can be built using --limited-api=yes.

Upstream clarification:
https://qt-project.atlassian.net/browse/PYSIDE-3485

Source repository:
https://code.qt.io/cgit/pyside/pyside-setup.git/

Build instructions:
https://doc.qt.io/qtforpython-6/building_from_source/index.html

## Upstream source download locations

Qt 6.12.0 source archives:
https://download.qt.io/archive/qt/6.12/6.12.0/submodules/

PySide6 and Shiboken6:
https://code.qt.io/cgit/pyside/pyside-setup.git/

Matching binding source tag: v6.12.0.

See docs/BUILD.md for application and installer build instructions.

These are version-matched upstream source references.
Exact corresponding-source coverage remains subject to verification.
