# Third-party notices

## Source-only distribution

QuickTray v1.1.0 is publicly distributed as source code.

The public application release contains QuickTray-Source.zip
and SHA256SUMS.txt, without precompiled executables,
installers or runtime DLLs.

Build.bat installs dependencies locally and allows users
to generate desktop and portable applications.

The dependency versions, bundled runtime descriptions
and redistribution considerations documented below relate
to locally tested binary builds.

Third-party components retain their respective licences.
The MIT licence applies to QuickTray application code
and does not override third-party licensing terms.

Public binary redistribution remains pending licensing
verification.


QuickTray application code is distributed under the MIT licence.
Bundled components retain their own licences and copyright notices.

## Dependency inventory

| Component | Version | Licence |
|---|---|---|
| Qt Core, Gui, Widgets, Network, SVG, translations and plugins | 6.12.0 | Applicable LGPLv3 and third-party terms |
| PySide6 | 6.12.0 | LGPLv3 option |
| Shiboken6 | 6.12.0 | LGPLv3 option |
| Python | 3.14.6 | PSF and third-party terms |
| PyInstaller | 6.22.3 | GPL with distribution exception |
| OpenSSL | 3.5.7 | Apache 2.0 |
| libffi | Version unverified; supplied with Python 3.14.6 | MIT-style; included in PYTHON-LICENSE.txt |
| Microsoft Visual C++ runtime | 14.42.34438.0 and 14.44.35211.0 | Microsoft terms; redistribution permissions pending verification |

## Licence files

The licenses directory contains collected licence texts
and upstream attribution material.

No commercial Qt licence is asserted.

## Windows runtime deployment

The tested offline installer includes the following
application-local Microsoft runtime libraries:

- VCRUNTIME140.dll
- VCRUNTIME140_1.dll
- MSVCP140.dll
- MSVCP140_1.dll
- MSVCP140_2.dll

Existing runtime versions and library locations are preserved.
Universal C Runtime and Windows API-set DLLs remain excluded.

All ten inspected runtime DLL copies had valid digital
signatures. Signature validity does not establish
redistribution permission.

Applicable Microsoft redistribution permissions remain
subject to verification before public distribution.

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
