# Build from source

QuickTray targets Windows.
Run commands from the repository root.

## Platform and architecture

The documented release environment targets Windows 11 x64.

Use a 64-bit Python environment and compatible x64 dependencies
when reproducing the existing release build.

The current installer configuration does not explicitly enforce
an x64-only architecture restriction.

Compatibility with 32-bit Windows and native ARM64 builds
has not been established.

## Development environment

- Python 3.14.6
- PySide6 and Shiboken6 6.12.0
- PyInstaller 6.22.3
- Inno Setup (exact release compiler version not recorded)

Install dependencies:

    python -m pip install -r requirements.txt
    python -m pip install PyInstaller==6.22.3
    python -m pip check
    python quicktray.py

Exit QuickTray before building.

## Application build

    python -m PyInstaller --noconfirm --clean QuickTray.spec

Expected output:

    dist/QuickTray/QuickTray.exe

Keep all accompanying runtime files.

## Offline installer

Install Inno Setup and make ISCC.exe available.

    ISCC.exe /Oinstaller\revised QuickTray.iss

Expected output:

    installer/revised/QuickTray-Setup.exe

The offline installer includes application-local
Microsoft Visual C++ v14 runtime DLLs from the build output.

Universal C Runtime and Windows API-set DLLs are excluded.

The bundled-runtime installer passed all eight functional
checks in Windows Sandbox with networking disabled.
No separate runtime installation was required.

Verify applicable Microsoft redistribution permissions
before public binary distribution.

## Release checksum

    $hash = (Get-FileHash .\installer\revised\QuickTray-Setup.exe -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  QuickTray-Setup.exe" | Set-Content -Encoding ascii .\installer\revised\SHA256SUMS.txt

## Release checklist

- Verify application functionality and installation.
- Record tested Windows versions and architecture.
- Record dependency and build-tool versions.
- Review licences and third-party notices.
- Provide corresponding-source access.
- Update release documentation and changelog.
- Publish the validated installer and checksum.

Do not commit generated build output.

See SOURCE_CODE.md and THIRD_PARTY_NOTICES.md
for licensing and source availability information.
