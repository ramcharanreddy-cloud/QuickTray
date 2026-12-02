# Build from source

QuickTray targets Windows. Run all commands from the repository root.

## Development environment

The current requirements file pins PySide6 to version 6.12.0.

Python 3.14.6 was reported in the Phase 10 development environment.

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller
python -m pip check
python quicktray.py
```

Record the actual Python, PySide6 and PyInstaller versions used for each release.

PyInstaller is not currently pinned in requirements.txt.

Exit QuickTray before building.

## Portable executable

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --icon=QuickTray.ico --add-data "QuickTray.ico;." --add-data "QuickTray.png;." --name QuickTray quicktray.py
```

Expected output: `dist/QuickTray.exe`.

## Directory-based build

The included `QuickTray.spec` defines a directory-based build with selected Qt components excluded.

```powershell
python -m PyInstaller --noconfirm --clean QuickTray.spec
```

Expected executable: `dist/QuickTray/QuickTray.exe`.

Keep the accompanying runtime files with this executable.

The directory-based build is not a standalone executable.

Both build configurations require release-candidate validation.

## Release checklist

- Verify application launch and single-instance protection.
- Verify tray and Orb dragging, resizing, collapse and expansion.
- Verify file and folder selection, thumbnails and image grouping.
- Verify incoming and outgoing drag-and-drop.
- Verify clipboard capture, search, pinning, clearing and persistence.
- Verify settings, themes, opacity and reduced-motion behavior.
- Verify shortcuts, startup registration, system tray and exit.
- Test on a Windows machine without Python installed.
- Scan the executable with antivirus and investigate warnings.
- Record tested Windows versions and architecture.
- Record dependency and build-tool versions.
- Review licensing and third-party notices.
- Update release documentation and changelog.

## Release checksum

For the validated portable executable:

```powershell
$hash = (Get-FileHash .\dist\QuickTray.exe -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  QuickTray.exe" | Set-Content -Encoding ascii .\dist\SHA256SUMS.txt
```

The planned release tag is `v1.1.0`, subject to final release approval.

Upload the validated executable and checksum to the GitHub release.

Do not commit generated build output to the source tree.

## Installer

The legacy Inno Setup configuration is retained for reference.

It currently contains an outdated application version and must be reviewed before producing a supported v1.1 installer.

The installer is not required for the portable release.
