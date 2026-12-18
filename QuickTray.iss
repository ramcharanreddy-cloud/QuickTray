#define MyAppName "QuickTray"
#define MyAppVersion "1.1.1"
#define MyAppPublisher "QuickTray"
#define MyAppURL "https://github.com/ramcharanreddy-cloud/QuickTray"
#define MyAppExeName "QuickTray.exe"

[Setup]
AppId=QuickTray.PublicEdition
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases

DefaultDirName={localappdata}\Programs\QuickTray
DefaultGroupName=QuickTray
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible

OutputDir=installer\v1.1.1
OutputBaseFilename=QuickTray-Setup-v1.1.1

SetupIconFile=QuickTray.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}

VersionInfoVersion=1.1.1.0
VersionInfoProductVersion=1.1.1.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=QuickTray Windows Installer
VersionInfoProductName={#MyAppName}

WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes

CloseApplications=yes
RestartApplications=no

[Files]
Source: "licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "PRIVACY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "SOURCE_CODE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "dist\installer-build\v1.1.1\QuickTray\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "ucrtbase.dll,api-ms-win-*.dll"

[Icons]
Name: "{group}\QuickTray"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch QuickTray"; Flags: nowait postinstall skipifsilent

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "QuickTray"; Flags: uninsdeletevalue

[Code]
function StringChangeForPowerShell(Value: String): String;
begin
  StringChangeEx(Value, '''', '''''', True);
  Result := Value;
end;
function InitializeUninstall(): Boolean;
var
  TargetPath, Command: String;
  ResultCode: Integer;
begin
  Result := False;
  TargetPath := ExpandConstant('{app}\{#MyAppExeName}');

  Command :=
    '$ErrorActionPreference = ''Stop''; ' +
    'if (-not [Environment]::Is64BitProcess) { exit 2 }; ' +
    'foreach ($p in @(Get-Process -Name QuickTray -ErrorAction SilentlyContinue)) { ' +
    'if (-not $p.Path) { exit 3 } }; ' +
    '$target = ''' + StringChangeForPowerShell(TargetPath) + '''; ' +
    '$processes = @(Get-Process -Name QuickTray -ErrorAction SilentlyContinue | ' +
    'Where-Object { $_.Path -eq $target }); ' +
    'foreach ($p in $processes) { ' +
    'if ($p.CloseMainWindow()) { [void]$p.WaitForExit(3000) }; ' +
    'if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction Stop; ' +
    'if (-not $p.WaitForExit(5000)) { exit 1 } } }; ' +
    '$remaining = @(Get-Process -Name QuickTray -ErrorAction SilentlyContinue | ' +
    'Where-Object { $_.Path -eq $target }); ' +
    'if ($remaining.Count -gt 0) { exit 1 }; ' +
    'exit 0';

  if Exec(
    ExpandConstant('{sysnative}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "' + Command + '"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode
  ) then
    Result := ResultCode = 0;

  if not Result then
  begin
    Log('QuickTray shutdown failed. Uninstallation aborted.');
    if not UninstallSilent then
      MsgBox('Unable to close QuickTray. Please exit QuickTray and try again.',
        mbError, MB_OK);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if not UninstallSilent then
      if MsgBox('Remove saved QuickTray preferences and favourite paths?', mbConfirmation, MB_YESNO) = IDYES then
        RegDeleteKeyIncludingSubkeys(HKCU, 'Software\QuickTray\SecureEdition');
end;
