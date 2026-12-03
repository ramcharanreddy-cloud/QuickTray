# Architecture

## Application entry point

- `quicktray.py`: application entry point.

## Core services

- `core/windows.py`: Windows integration, application lifecycle, single-instance protection, global hotkey and notification-area integration.
- `core/scanner.py`: background folder scanning and image thumbnail decoding.
- `core/security.py`: local path and supported-file validation.
- `core/settings.py`: preferences, settings interface and startup registration.
- `core/clipboard.py`: clipboard history and entry management.

## User interface

- `ui/window.py`: tray coordination, application state and file actions.
- `ui/glass_shelf.py`: adaptive toolbar, navigation and Orb components.
- `ui/tray_surface.py`: tray surfaces and interaction components.
- `ui/file_grid.py`: file cards, adaptive layout and drag-and-drop.
- `ui/clipboard_view.py`: clipboard cards, search and interaction handling.
- `ui/browser.py`: browser-related helpers.
- `ui/dialogs.py`: shared dialog handling.
- `ui/menus.py`: menu and image-stack interaction helpers.

## Design and motion systems

- `ui/design.py`: shared design tokens, geometry, typography and motion timings.
- `ui/themes.py`: theme and appearance management.
- `ui/materials.py`: shared visual material helpers.
- `ui/icons.py`: application icon rendering.
- `ui/motion.py`: shared animation channels, easing and reduced-motion support.
- `ui/motion_button.py`: animated toolbar controls.
- `ui/interaction.py`: shared interaction helpers.
- `ui/animations.py`: animation utilities.
- `ui/effects.py`: visual effects and transitions.

## Modular settings and dialogs

The settings interface is organized into dedicated UI modules:

- ui/settings_dialog.py
- ui/settings_controls.py
- ui/settings_navigation.py
- ui/settings_row.py
- ui/settings_stack.py
- ui/settings_theme.py

Shared Soft Surface message dialogs are implemented in:

- ui/soft_surface_dialog.py

Keep settings components modular and preserve the existing
application behavior when making changes.

## Execution model

The scanner runs in a Qt worker thread and returns results to the UI thread.

File paths are passed to compatible destinations through Qt drag-and-drop or clipboard MIME data.

QuickTray supports expanded tray and collapsed Orb states, adaptive layouts, clipboard history, image grouping and live appearance preferences.

## Design specification

See [design.md](design.md) for the approved design direction, component specifications and interaction requirements.

## Maintainability

Preserve existing functionality and visual behavior when refactoring.

Keep shared design tokens and motion utilities centralized.

Validate changes through targeted tests and application regression testing.

## Update service

The update mechanism is implemented in core/updates.py
and integrated into the settings interface.

- Uses the official GitHub Releases API over HTTPS.
- Checks for updates only when requested by the user.
- Rejects draft and prerelease versions.
- Compares numeric application versions.
- Checks for the QuickTray-Source.zip release asset.
- Handles network errors, timeouts and API rate limits.
- Opens the official release page when an update is available.
- Does not automatically download or install updates.

## Local build architecture

Build.bat provides three execution modes:

- Desktop: directory-based PyInstaller application.
- Portable: single-file PyInstaller executable.
- Run: direct Python execution.

Dependencies are managed in an isolated .selfbuild environment.

QuickTray.spec defines the desktop build.
QuickTray-Portable.spec defines the portable build.

Generated build files remain local and are excluded from Git.
Public application releases contain source code and checksums.
