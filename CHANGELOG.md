# Changelog

## 1.1.0 - Stable release preparation

### Added
- Clipboard history with text and image support.
- Clipboard search, pinning and pause controls.
- File and clipboard notification badges.
- Redesigned settings experience.

### Improved
- Fluid toolbar and navigation.
- Tray and Orb interactions.
- Image stacking and adaptive layouts.
- Animation consistency and reduced-motion support.
- Recent file selection efficiency.
- Clipboard preview and thumbnail caching.

### Maintenance
- Modular settings components.
- Source code cleanup.
- Updated architecture and build documentation.
- Unified application confirmation and information dialogs.
- Stabilized Windows dialog rendering.
- Restored startup handling and single-instance protection.
- Optimized bundled package size.
- Added a per-user Windows installer.

### Distribution
- Selected the offline Windows installer.
- Bundled application-local Microsoft Visual C++ runtime DLLs.
- Excluded Universal C Runtime and Windows API-set DLLs.
- Removed the separate runtime installation requirement.
- Passed all eight offline Windows Sandbox checks:
  installation, startup, global shortcut, Tray and Orb,
  drag-and-drop, clipboard history, settings and uninstallation.
- Preserved alternative distributions in Git history.
- Removed obsolete distribution files and unrelated upstream examples.
- Updated build and source availability documentation.

## 1.0.0 — Initial portable release (planned)

- Floating Glass Shelf and Floating Island layouts.
- Recent file scanning, thumbnails, favourites and image filtering.
- Native drag-and-drop and file context actions.
- Global shortcut, notification-area controls and optional Windows startup.
- Dark, light and system appearance.

This version label is for public distribution; earlier internal development versions used v9.x labels.
