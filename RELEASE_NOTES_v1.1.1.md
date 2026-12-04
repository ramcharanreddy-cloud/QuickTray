# QuickTray v1.1.1

A maintenance release focused on security, reliability,
build performance and reduced storage requirements.

## Improvements

- Reduced dependency footprint using PySide6 Essentials.
- Faster repeated desktop and portable builds.
- Safer build staging, recovery and SHA-256 generation.
- Improved Windows startup registration and diagnostics.
- Improved clipboard privacy marker handling.
- Enforced file scanner extension restrictions.
- Added a minimum pip security baseline.

## Distribution

QuickTray remains source-only.
Extract QuickTray-Source.zip and run Build.bat.

Python 3.14 is required.

## Validation

All 12 final manual functional checks passed.

## Known limitations

- Startup compatibility on the second laptop remains unverified.
- Extended active-use memory stability testing is pending.
- Native-library security review is not exhaustive.
