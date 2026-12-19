
<div align="center">

<img src="QuickTray.png" alt="QuickTray logo" width="112" />

# QuickTray

**Your files. One gesture away.**

A lightweight floating file tray for Windows. Keep screenshots, downloads and recent files within reach without interrupting your workflow.

![Windows](https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?style=flat-square)
![Version](https://img.shields.io/badge/version-v1.1.1-805AD5?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)

[![Download QuickTray](https://img.shields.io/badge/Download%20for%20Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/ramcharanreddy-cloud/QuickTray/releases/download/v1.1.1/QuickTray-Setup-v1.1.1.exe)

Windows x64 · 21.13 MB · No Python installation required

[Releases](../../releases) · [Getting started](#getting-started) · [Build from source](#development)

</div>

---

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

### Install QuickTray

1. Download [QuickTray Setup](https://github.com/ramcharanreddy-cloud/QuickTray/releases/download/v1.1.1/QuickTray-Setup-v1.1.1.exe).
2. Run the installer and follow the setup instructions.
3. Launch QuickTray.

Press **Ctrl + Shift + Space** to show or hide QuickTray.

### System requirements

- Windows 11 x64 (tested platform).
- Compatible Microsoft Visual C++ x64 Redistributable.

No separate Python installation or manual build is required.

If the Microsoft runtime is missing or outdated, Setup provides an official download link. Install the runtime and reopen QuickTray Setup.

> **Note:** The installer is currently unsigned and may trigger a Microsoft Defender SmartScreen warning. Download only from the official repository and verify the checksum before running.

### Verify your download

Download `SHA256SUMS.txt` from [GitHub Releases](../../releases/latest).

```powershell
Get-FileHash .\QuickTray-Setup-v1.1.1.exe -Algorithm SHA256
```

Compare the result with the corresponding entry in `SHA256SUMS.txt`.

### Uninstallation

Open Windows Settings → Apps → Installed apps → QuickTray → Uninstall.

The uninstaller offers the option to remove saved preferences and favourite paths.

## Everyday controls

| Action | Control |
| --- | --- |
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

QuickTray scans the immediate contents of configured local folders, including Windows Downloads, Desktop, Documents, Pictures and Screenshots where available. It displays favourites and up to 30 additional recent files.

Local path and file safety checks exclude hidden/system files, network drives and reparse/offline paths. These checks are not a security sandbox or malware scanner.

Preferences, watched folder paths and favourites are stored locally using Qt settings. Optional startup uses the current user's Windows Run registry entry.

Dragging or copying a file hands it to the destination application; that application's privacy policy applies.

See [privacy policy](PRIVACY.md) and [security policy](SECURITY.md).

## Development

### Requirements

- Windows x64.
- Python 3.14 (64-bit).
- Internet connection for initial dependency installation.

### Build from source

1. Download `QuickTray-Source.zip` from [GitHub Releases](../../releases/latest) or clone the repository.
2. Verify the archive checksum if downloading a ZIP.
3. Extract the archive.
4. Run `Build.bat` and select a mode.

| Mode | Description |
| --- | --- |
| Portable | Build a single executable. |
| Desktop | Build a directory-based application. |
| Run | Launch directly without building. |

### Command-line options

```powershell
.\Build.bat desktop
.\Build.bat portable
.\Build.bat run
```

Dependencies are managed in an isolated `.selfbuild` environment.

See [build instructions](docs/BUILD.md) and [contributing](CONTRIBUTING.md).

## Project status

QuickTray v1.1.1 provides a Windows installer alongside its source distribution.

Installation, application functionality and uninstallation have been tested on multiple Windows computers.

Extended memory stability testing and native-library security review remain pending.

See [changelog](CHANGELOG.md) and [release notes](../../releases/latest).

## Licence

QuickTray application code is licensed under the [MIT Licence](LICENSE).

Third-party dependencies retain their respective licences.

- [Third-party notices](https://github.com/ramcharanreddy-cloud/QuickTray/blob/5d185bf/THIRD_PARTY_NOTICES.md)
- [Source availability and library replacement](https://github.com/ramcharanreddy-cloud/QuickTray/blob/5d185bf/SOURCE_CODE.md)
- [Installer build source](https://github.com/ramcharanreddy-cloud/QuickTray/tree/5d185bf)
- [Upstream Qt and PySide6 source archives](../../releases/tag/upstream-6.12.0)

Corresponding-source and third-party notice verification remains incomplete.

---

<div align="center">

<img src="QuickTray.png" alt="QuickTray" width="40" />

**QuickTray**

Your files. One gesture away.

</div>
