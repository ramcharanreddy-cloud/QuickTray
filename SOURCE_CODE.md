# Source availability and library replacement

## Current distribution model

QuickTray v1.1.0 is distributed as source code only.

Public release assets consist of QuickTray-Source.zip and
SHA256SUMS.txt. Precompiled applications, installers and
runtime DLLs are not included in these release assets.

Users can build QuickTray locally using:

    .\Build.bat desktop
    .\Build.bat portable
    .\Build.bat run

Dependencies are installed locally in an isolated Python
environment and remain subject to their respective licences.

References to bundled libraries, installer configurations
and library replacement below relate to local binary builds,
not the current public source-only release.

Public binary distribution remains pending licensing verification.


## QuickTray source

https://github.com/ramcharanreddy-cloud/QuickTray

Build environment:

- Python 3.14.6
- PySide6, Shiboken6 and Qt 6.12.0
- PyInstaller 6.22.3

Build from the matching application source checkout:

    python -m PyInstaller --noconfirm --clean QuickTray.spec

## Library source archives

QuickTray-hosted source archives:

https://github.com/ramcharanreddy-cloud/QuickTray/releases/tag/upstream-6.12.0

This release contains the five Qt and PySide6 source archives
listed below, together with their SHA256 checksums.

These archives are available independently of the application
installer. Users do not need to download them to run QuickTray.

The original upstream references are retained below for
provenance and build information.

Version-matched Qt 6.12.0 archives:

- qtbase-everywhere-src-6.12.0.tar.xz
- qtsvg-everywhere-src-6.12.0.tar.xz
- qtimageformats-everywhere-src-6.12.0.tar.xz
- qttranslations-everywhere-src-6.12.0.tar.xz

Download directory:
https://download.qt.io/archive/qt/6.12/6.12.0/submodules/

PySide6 and Shiboken6 source:

- pyside-setup-everywhere-src-6.12.0.tar.xz
- Matching upstream tag: v6.12.0

Source repository:
https://code.qt.io/cgit/pyside/pyside-setup.git/

Upstream binding clarification:
https://qt-project.atlassian.net/browse/PYSIDE-3485

Upstream binding build instructions:
https://doc.qt.io/qtforpython-6/building_from_source/index.html

The upstream clarification identifies tag v6.12.0 for the
binding wheels and --limited-api=yes for compatible builds.

These are version-matched source references. Exact corresponding
source coverage, including applicable patches and build scripts,
remains subject to verification before public binary distribution.

See docs/BUILD.md for application and installer build instructions.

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

## Windows runtime deployment

The tested offline installer includes application-local
Microsoft Visual C++ v14 runtime DLLs.

No separate runtime installation was required during
offline Windows Sandbox testing.

Universal C Runtime and Windows API-set DLLs are excluded.
QuickTray relies on the corresponding Windows system components.

Microsoft runtime redistribution information:
https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files

Applicable redistribution permissions remain subject to
verification before public binary distribution.
