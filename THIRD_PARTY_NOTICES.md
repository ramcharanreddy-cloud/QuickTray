# Third-party notices — draft inventory

QuickTray's own MIT terms do not replace the licences of bundled libraries. All upstream copyright notices remain applicable.

| Bundled component | Licence / action |
|---|---|
| Qt Core, Gui, Widgets, Network, Svg and retained plugins; Qt 6.12.0 | LGPLv3 intended; verify module and embedded third-party terms |
| PySide6 and Shiboken6 6.12.0 | LGPLv3 intended |
| Python 3.14.6 and standard library | PSF and included third-party terms |
| PyInstaller 6.22.3 bootloader | GPL with distribution exception; see COPYING |
| OpenSSL (two DLL pairs) | Apache 2.0 for OpenSSL 3; confirm exact builds and notices |
| libffi | MIT-style terms; confirm version and copyright |
| opengl32sw.dll | Verify exact software renderer build and its third-party notices (including Mesa/LLVM if applicable) |
| Microsoft Visual C++ and Universal CRT files | Microsoft redistribution terms; confirm provenance and redistribution rights |

Initial licence texts are in `licenses/`. The inventory is not a substitute for the actual upstream copyright and attribution texts. Before binary publication, add applicable notices for the exact distributed builds, including Qt's embedded third-party components, and complete SOURCE_CODE.md. No commercial Qt licence is asserted.

Upstream references: https://doc.qt.io/qt-6/licenses-used-in-qt.html ; https://www.qt.io/development/open-source-lgpl-obligations ; https://www.openssl.org/ ; https://github.com/libffi/libffi ; https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
