# Build from source

QuickTray is distributed as source code. Public releases do not
include precompiled executables or installers.

## Requirements

- Windows 11 x64 (tested platform).
- Python 3.14 (64-bit).
- Internet connection for initial dependency installation.
- Sufficient storage for dependencies and generated builds.

Compatibility with 32-bit Windows and native ARM64 builds
has not been established.

## Quick start

Download QuickTray-Source.zip and SHA256SUMS.txt from GitHub Releases.

Verify the archive checksum:

    Get-FileHash .\QuickTray-Source.zip -Algorithm SHA256

Compare the result with the published SHA256SUMS.txt.
Extract the archive only after confirming the checksum matches.

Open the extracted folder and run Build.bat.

## Build modes

Run these commands from the project root.

### Desktop application

    .\Build.bat desktop

Builds a directory-based application.

Keep the executable and all accompanying runtime files together.

### Portable application

    .\Build.bat portable

Builds a single portable executable.

### Run without building

    .\Build.bat run

Launches QuickTray directly using Python.

## Dependency management

Build.bat creates an isolated .selfbuild environment and
installs required dependencies when necessary.

Tested development environment:

- Python 3.14.6
- PySide6 and Shiboken6 6.12.0
- PyInstaller 6.22.3

Exit QuickTray before rebuilding.

## Build output

Generated applications are stored under dist/selfbuild.
The build script displays the output location after completion.

SHA-256 checksum manifests are generated automatically.

- Portable builds: covers QuickTray.exe.
- Desktop builds: covers all generated application files,
  including accompanying runtime files.

Checksums are generated using Python's built-in hashlib.
Checksum verification confirms file integrity, not authenticity.

Locally generated executables are unsigned.
Investigate security warnings rather than disabling protection.

## Optional local installer development

QuickTray.iss is retained for local installer development.

Inno Setup is not required for the standard self-build modes.

Public binary distribution remains pending licensing verification,
including applicable Microsoft runtime redistribution permissions.

## Source-only release checklist

- Verify application functionality.
- Test desktop, portable and direct-run modes.
- Record tested Windows and dependency versions.
- Review licences and third-party notices.
- Update release documentation and changelog.
- Exclude generated builds, virtual environments and temporary files.
- Prepare QuickTray-Source.zip.
- Generate and verify SHA256SUMS.txt.
- Publish the validated source archive and checksum.

Do not commit generated build output.

See SOURCE_CODE.md and THIRD_PARTY_NOTICES.md
for licensing and source availability information.

## Build safety and storage optimization

- Runtime dependencies use PySide6 Essentials instead of the full PySide6 distribution.
- Existing compatible dependencies are reused.
- New pip downloads are not retained in the download cache.
- PyInstaller work caches are reused for subsequent builds.
- New builds are generated in an isolated staging directory.
- Output structure and SHA-256 manifests are generated before promotion.
- Existing builds are preserved during compilation.
- Failed promotion attempts restore the previous build when possible.
- Interrupted replacement is recovered when the recovery state is unambiguous.
- A build lock prevents concurrent build transactions.
- Temporary staging and recovery files are cleaned when possible.

### Measured development results

| Metric | Before | After |
|---|---:|---:|
| Dependency environment | 678.83 MiB | 240.45 MiB |
| Local build storage | 915.01 MiB | 391.88 MiB |
| Desktop build duration | 95.29 s | 7.30 s |
| Portable build duration | 59.37 s | 3.52 s |

Storage measurements include local build artifacts but exclude
the shared pip cache. Build durations compare initial builds
with unchanged-source repeat builds using warm caches.
Results vary by hardware and source changes.

### Verification limitations

Checksums verify file integrity, not publisher authenticity.
Build validation does not guarantee runtime functionality.
Startup behavior has been verified on the development machine;
verification on the originally affected laptop remains pending.
