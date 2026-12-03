# QuickTray privacy statement

QuickTray is a local Windows file tray and clipboard manager. The reviewed application code does not implement telemetry, accounts, advertising, automatic uploads or remote analytics.

QuickTray reads file names, paths, timestamps and supported image contents for thumbnails from configured local folders. By default it checks Downloads, Desktop, Documents, Pictures and Screenshots where available. Scans are non-recursive. Preferences, favourites and custom folder paths are saved locally through Qt QSettings (QuickTray / SecureEdition). Optional startup writes a current-user Windows Run entry.

Copying a file or path places it on the Windows clipboard. Dragging or opening a file passes it to the chosen application, which may have its own data handling practices. Windows clipboard history or sync may retain copied information depending on system settings.

Use Settings > Clear favourites and custom folders to reset those lists.

The offline uninstaller removes the QuickTray startup entry and offers to remove saved preferences and favourite paths. Original user files are not removed.

If preferences are retained, they remain under HKEY_CURRENT_USER\Software\QuickTray\SecureEdition.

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

### Clipboard storage and retention

QuickTray maintains its clipboard history in application memory.
The history manager uses limits of 50 entries, 10 pinned entries
and a 32 MiB content budget. Pinned entries are protected from
normal history eviction.

Local file URL clipboard entries are excluded from capture.
Clipboard entries managed in memory are not saved by the
clipboard history manager to a persistent history database.

Clearing QuickTray history does not clear the Windows clipboard
or Windows clipboard history.

## Update checks

QuickTray checks the GitHub Releases API only when the
user selects Check for updates in Settings.

There are no automatic or scheduled update checks.

GitHub may receive standard network information,
including the IP address and HTTP request headers.

QuickTray does not transmit clipboard contents, local
file paths, saved preferences or device identifiers as
part of the update request.

Updates are not downloaded or installed automatically.
Users can open the official GitHub release page and
install updates manually.

## Source-only distribution and local builds

QuickTray is publicly distributed as source code.

The self-build script installs required dependencies
locally and may require internet access during setup.

Generated applications and the isolated Python environment
remain on the user's computer.

Removing the extracted source or generated application
does not automatically remove locally stored preferences
or Windows startup entries.

Any installer and uninstaller references in this document
apply to optional locally generated installer builds.

## Sensitive clipboard content

Clipboard history may capture sensitive text and images,
including passwords and other confidential information.

Users can pause clipboard history before copying sensitive
information and clear existing history when necessary.

Clearing history removes application-held entries but
does not guarantee secure erasure from system memory or
the Windows clipboard.
