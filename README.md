<div align="center">
  <img src="QuickTray.png" alt="QuickTray logo" width="112" />
  <h1>QuickTray</h1>
  <p><strong>Your files. One gesture away.</strong></p>
  <p>A lightweight floating file tray for Windows. Keep screenshots, downloads and recent files within reach without interrupting your workflow.</p>
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square" />
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6-41CD52?style=flat-square" />
  <img alt="Source-only" src="https://img.shields.io/badge/distribution-source--only-805AD5?style=flat-square" />
  <p><a href="../../releases"><strong>Releases</strong></a> · <a href="#getting-started">Getting started</a> · <a href="#development">Build from source</a></p>
</div>

## Overview

QuickTray brings recent local files into a compact floating workspace. Drag a screenshot into a compatible application, pin a frequently used document, or switch between two layouts without opening File Explorer.

## Features

| Feature | Description |
| --- | --- |
| Floating Glass Shelf | Compact file grid with quick controls. |
| Floating Orb | Compact collapsible interface with animated transitions. |
| Clipboard history | Text and image history with search, pinning and pause controls. |
| Notifications | File and clipboard notification badges. |
| Motion | Refined animations and reduced-motion support. |
| Drag and drop | Drag supported files into compatible applications. |
| Recent files | Background refresh of watched folders, with image thumbnails. |
| Image stack | Filter the tray to images using the three-dot menu. |
| Quick actions | Open with confirmation, copy file or path, pin favourites, reveal in Explorer. |
| Personalisation | Dark, light and system appearance; always-on-top and optional startup. |
| Local-first design | File scanning and preferences are handled locally by the application. |

## Getting started

### Requirements

- Windows 11 x64 (tested platform).
- Python 3.14 (64-bit).
- Internet connection for initial dependency installation.

### Build QuickTray locally

1. Download `QuickTray-Source.zip` and `SHA256SUMS.txt` from [GitHub Releases](../../releases/latest).
2. Verify the archive checksum using PowerShell:

       Get-FileHash .\QuickTray-Source.zip -Algorithm SHA256

3. Compare the hash with `SHA256SUMS.txt`.
4. Extract the source archive.
5. Run `Build.bat` and select a mode.

| Mode | Description |
|---|---|
| Portable | Build a single executable. |
| Desktop | Build a directory-based application. |
| Run | Launch directly without building. |

The script manages dependencies in an isolated Python environment.

Press **Ctrl + Shift + Space** to show or hide QuickTray.

Public releases contain source code, not precompiled executables or installers.

## Everyday controls

| Action | Control |
|---|---|
| Show / hide | Ctrl + Shift + Space or system tray icon |
| Collapse to Orb | Click the QuickTray logo |
| Expand tray | Click the Orb |
| Switch workspace | Files / Clipboard navigation |
| Add watched folder | Plus button |
| Search clipboard | Clipboard search |
| Pause clipboard history | Pause control |
| Refresh files | Three-dot menu |
| Settings | Three-dot menu |
| Open file | Double-click, then confirm |
| Copy / pin / reveal | Right-click file |
| Exit | Three-dot menu or system tray menu |

## Privacy and file handling

QuickTray scans the immediate contents of configured local folders, including Windows Downloads, Desktop, Documents, Pictures and Screenshots where available. It displays favourites and up to 30 additional recent files. It applies local path and file safety checks to exclude hidden/system files, network drives and reparse/offline paths. These checks are not a security sandbox or malware scanner.

Preferences, watched folder paths and favourites are stored locally using Qt settings. Optional startup uses the current user's Windows Run registry entry. Dragging or copying a file hands it to the destination application; that application's privacy policy applies. See [security policy](SECURITY.md).

## Development

Clone the repository and run `Build.bat` from the project root.

Command-line options:

    .\Build.bat desktop
    .\Build.bat portable
    .\Build.bat run

Dependencies are managed in an isolated `.selfbuild` environment.

See [build instructions](docs/BUILD.md) and [contributing](CONTRIBUTING.md).

## Project status

QuickTray v1.1.0 is available as a stable source-only release.

Users can build desktop and portable executables locally using Build.bat.

Public binary distribution remains pending licensing verification.

QuickTray application code is MIT-licensed.
Third-party dependencies retain their respective licences.

See [changelog](CHANGELOG.md),
[third-party notices](THIRD_PARTY_NOTICES.md),
[source availability](SOURCE_CODE.md)
and [privacy](PRIVACY.md).
