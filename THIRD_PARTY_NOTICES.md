# Third-party notices

## Distribution

QuickTray v1.1.1 is currently distributed as source code.
A standalone Windows installer has been prepared and functionally tested.

QuickTray application code is licensed under MIT.
Third-party components retain their respective licences
and copyright notices.

Public binary distribution remains pending licensing
verification and final installer testing.

## Dependency inventory

| Component | Version | Licence |
|---|---|---|
| Qt Core, Gui, Widgets, Network, SVG and plugins | 6.12.0 | Applicable LGPLv3 and third-party terms |
| PySide6 | 6.12.0 | LGPLv3 option |
| Shiboken6 | 6.12.0 | LGPLv3 option |
| Python | 3.14.6 | PSF and third-party terms |
| PyInstaller | 6.22.3 | GPL with distribution exception |
| OpenSSL | 3.5.7 | Apache 2.0 |
| libffi | Version unverified; supplied with Python 3.14.6 | MIT-style; included in PYTHON-LICENSE.txt |
| Microsoft Visual C++ x64 runtime | External prerequisite | Microsoft terms; not intended to be bundled |

## Licence files

The licenses directory contains collected licence texts
and upstream attribution material.

No commercial Qt licence is asserted.

## Windows runtime deployment

The installer excludes Microsoft Visual C++
runtime DLLs, Universal C Runtime DLLs and Windows
API-set DLLs.

Users requiring the Visual C++ runtime can obtain it
directly from Microsoft.

https://aka.ms/vs/17/release/vc_redist.x64.exe

Final installer verification remains pending.

## Distribution status

Version-matched sources and collected licensing materials
are documented in SOURCE_CODE.md.

Exact corresponding-source coverage and applicable
third-party notice completeness remain subject to verification.

## References

- https://doc.qt.io/qt-6/licenses-used-in-qt.html
- https://www.qt.io/development/open-source-lgpl-obligations
- https://www.openssl.org/
- https://github.com/libffi/libffi
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
