# QuickTray Portable Edition

## Getting started

Download QuickTray.exe and launch it directly.

No installation, separate Python installation or
additional dependency downloads are required.

## System requirements

- Windows 11 x64 (locally tested)
- Approximately 30 MiB for the executable
- Additional temporary storage during execution

## Storage and preferences

QuickTray extracts its bundled runtime into a temporary
directory during execution.

Normal termination is expected to remove that directory.

Application preferences may remain in Windows settings.
Portable distribution does not imply zero system traces.

## Build instructions

From the configured development environment:

    python -m PyInstaller --noconfirm --clean --distpath dist/portable --workpath build/portable QuickTray-Portable.spec

## Distribution status

- Local functionality testing: passed
- Clean-machine portable testing: not performed
- Digital signature: unsigned
- Bundled dependency licensing: pending verification

QuickTray application source is licensed under MIT.
Bundled dependencies retain their respective licences.
