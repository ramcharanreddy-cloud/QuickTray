[Setup]
AppId=QuickTray.OnlinePreview
AppName=QuickTray Online Preview
AppVersion=1.1.0
DefaultDirName={localappdata}\Programs\QuickTray-Online
DefaultGroupName=QuickTray Online Preview
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
OutputDir=installer\online
OutputBaseFilename=QuickTray-Setup
SetupIconFile=QuickTray.ico
UninstallDisplayIcon={app}\app\QuickTray.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AppMutex=Local\QuickTray.Application.v7

[Files]
Source: "build\online-payload\*"; DestDir: "{app}\app"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{tmp}\runtime\*"; DestDir: "{app}\python"; Flags: external ignoreversion recursesubdirs createallsubdirs; ExternalSize: 251658240

[Icons]
Name: "{group}\QuickTray"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\quicktray.py"""; WorkingDir: "{app}\app"; IconFilename: "{app}\app\QuickTray.ico"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\quicktray.py"""; WorkingDir: "{app}\app"; Description: "Launch QuickTray"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\app\__pycache__"
Type: filesandordirs; Name: "{app}\app\core\__pycache__"
Type: filesandordirs; Name: "{app}\app\ui\__pycache__"
Type: dirifempty; Name: "{app}\app\core"
Type: dirifempty; Name: "{app}\app\ui"
Type: dirifempty; Name: "{app}\app"
Type: dirifempty; Name: "{app}"

[Code]
var
  DownloadPage: TDownloadWizardPage;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(
    'Downloading dependencies',
    'Downloading the private QuickTray runtime.',
    nil);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  RuntimeDir: String;
  ExitCode: Integer;
  Args: String;
begin
  Result := '';
  RuntimeDir := ExpandConstant('{tmp}\runtime');

  DownloadPage.Clear;
  DownloadPage.Add('https://www.python.org/ftp/python/3.14.6/python-3.14.6-embed-amd64.zip', 'python.zip', 'DF901E84A896FF1EE720AD03377E0C8D8C2244FDA79808AEEAFF6316DF1CB75C');
  DownloadPage.Add('https://files.pythonhosted.org/packages/03/61/9a7e32a37b224f68506785bfb0f288d516098ec71681782d72b695a6c95d/pyside6_essentials-6.12.0-cp310-abi3-win_amd64.whl', 'essentials.zip', 'c9a95102aa23c1f86516a30d5a9be37552d324eee7e567eb7508973f1218cb42');
  DownloadPage.Add('https://files.pythonhosted.org/packages/2a/b6/bee97e7a2edeab72aafabb46ee5adc939790a638d107860b4cad7a20e407/shiboken6-6.12.0-cp310-abi3-win_amd64.whl', 'shiboken.zip', 'a1906cb8116869178c64b6bab52623bbc8b4ceed7b30bfc3c9aa0f6e67f6438e');

  DownloadPage.Show;

  try
    try
      DownloadPage.Download;

      ForceDirectories(RuntimeDir);

      Args := '-xf "' + ExpandConstant('{tmp}\python.zip') +
        '" -C "' + RuntimeDir + '"';

      if not Exec(ExpandConstant('{sys}\tar.exe'), Args,
        '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
        RaiseException('Python extraction could not start.');

      if ExitCode <> 0 then
        RaiseException('Python extraction failed.');

      ForceDirectories(RuntimeDir + '\Lib\site-packages');

      Args := '-xf "' + ExpandConstant('{tmp}\essentials.zip') +
        '" -C "' + RuntimeDir + '\Lib\site-packages"';

      if not Exec(ExpandConstant('{sys}\tar.exe'), Args,
        '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
        RaiseException('Qt extraction could not start.');

      if ExitCode <> 0 then
        RaiseException('Qt extraction failed.');

      Args := '-xf "' + ExpandConstant('{tmp}\shiboken.zip') +
        '" -C "' + RuntimeDir + '\Lib\site-packages"';

      if not Exec(ExpandConstant('{sys}\tar.exe'), Args,
        '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
        RaiseException('Shiboken extraction could not start.');

      if ExitCode <> 0 then
        RaiseException('Shiboken extraction failed.');

      if not SaveStringToFile(
        RuntimeDir + '\python314._pth',
        'python314.zip' + #13#10 +
        '.' + #13#10 +
        'Lib\site-packages' + #13#10 +
        '..\app' + #13#10 +
        'import site' + #13#10, False) then
        RaiseException('Runtime configuration failed.');

      if not Exec(RuntimeDir + '\python.exe',
        '-c "from PySide6 import QtCore, QtGui, QtWidgets"',
        RuntimeDir, SW_HIDE, ewWaitUntilTerminated, ExitCode) then
        RaiseException('Runtime validation could not start.');

      if ExitCode <> 0 then
        RaiseException('Qt runtime validation failed.');

    except
      Result := GetExceptionMessage;
    end;
  finally
    DownloadPage.Hide;
  end;
end;



procedure CurUninstallStepChanged(
  CurUninstallStep: TUninstallStep);
var
  Command: String;
  RuntimePath: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    RuntimePath := ExpandConstant(
      '{app}\python\pythonw.exe');

    if RegQueryStringValue(
      HKCU,
      'Software\Microsoft\Windows\CurrentVersion\Run',
      'QuickTray',
      Command) then
    begin
      if (Pos(Lowercase('"' + RuntimePath + '" '),
          Lowercase(Command)) = 1) or
         (Pos(Lowercase(RuntimePath + ' '),
          Lowercase(Command)) = 1) then
        RegDeleteValue(
          HKCU,
          'Software\Microsoft\Windows\CurrentVersion\Run',
          'QuickTray');
    end;
  end;
end;
