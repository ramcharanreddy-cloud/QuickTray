# QuickTray privacy statement

QuickTray is a local Windows file tray. The reviewed application code does not implement telemetry, accounts, advertising, automatic uploads or remote analytics.

QuickTray reads file names, paths, timestamps and supported image contents for thumbnails from configured local folders. By default it checks Downloads, Desktop, Documents, Pictures and Screenshots where available. Scans are non-recursive. Preferences, favourites and custom folder paths are saved locally through Qt QSettings (QuickTray / SecureEdition). Optional startup writes a current-user Windows Run entry.

Copying a file or path places it on the Windows clipboard. Dragging or opening a file passes it to the chosen application, which may have its own data handling practices. Windows clipboard history or sync may retain copied information depending on system settings.

Use Settings > Clear favourites and custom folders to reset those lists. Disable Start with Windows before uninstalling QuickTray if you no longer want startup. This does not delete original files or all saved preferences. On Windows, remaining QuickTray settings can be removed from HKEY_CURRENT_USER\Software\QuickTray\SecureEdition after exiting, if desired.

## Clipboard history

QuickTray supports clipboard history containing copied text
and images. Clipboard content may contain sensitive information.

Users can search, pin, restore, pause and clear clipboard
history through the application controls.

Pausing clipboard history prevents new history collection;
it does not automatically erase existing entries.

Windows clipboard history and synchronization are separate
operating-system features.

For questions, use the repository's issue tracker without posting private file names or paths. GitHub's own privacy terms apply when visiting the repository.
