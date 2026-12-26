; Inno Setup 6.3+ (Unicode). Build the Windows x64 executable first.
#ifndef AppVersion
#define AppVersion "1.2.1"
#endif
#ifndef RequiredVCMajor
#error "Required VC runtime version is missing. Build using build_installer.py."
#endif
#define AppName "Shadows way"
#define AppExe "Shadows way.exe"
[Setup]
AppId={{D9F7B7CE-5A24-4671-8526-2D704D76D2B3}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Shadows Captains
AppPublisherURL=https://github.com/Notchcrus/Shadows-way
AppUpdatesURL=https://github.com/Notchcrus/Shadows-way/releases
AppSupportURL=https://github.com/Notchcrus/Shadows-way/issues
DefaultDirName={localappdata}\Programs\Shadows way
DefaultGroupName=Shadows way
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=Shadows_way_{#AppVersion}_Setup
SetupIconFile=assets\logo.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=yes
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
[CustomMessages]
english.VCRuntimeMissing=Shadows way requires Microsoft Visual C++ Redistributable x64 version {#RequiredVCMajor}.{#RequiredVCMinor}.{#RequiredVCBuild}.{#RequiredVCRevision} or newer. Open the official Microsoft download page? Install the x64 package, then run this setup again.
russian.VCRuntimeMissing=Для Shadows way необходим Microsoft Visual C++ Redistributable x64 версии {#RequiredVCMajor}.{#RequiredVCMinor}.{#RequiredVCBuild}.{#RequiredVCRevision} или новее. Открыть официальный сайт Microsoft? Установите пакет x64 и снова запустите установщик.
english.VCRuntimeOpenFailed=Could not open the Microsoft website. Visit https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
russian.VCRuntimeOpenFailed=Не удалось открыть сайт Microsoft. Перейдите на https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Files]
Source: "dist\Shadows way {#AppVersion}\Shadows way {#AppVersion}.exe"; DestDir: "{app}"; DestName: "{#AppExe}"; Flags: ignoreversion
Source: "dist\Shadows way {#AppVersion}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\Shadows way {#AppVersion}\Licenses\*"; DestDir: "{app}\Licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\Shadows way {#AppVersion}\BUILD_INFO.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\Shadows way {#AppVersion}\START_HERE.txt"; DestDir: "{app}"; Flags: ignoreversion
; Remove obsolete app-local copies from previous test installations only.
[InstallDelete]
Type: files; Name: "{app}\_internal\api-ms-win-core-*.dll"
Type: files; Name: "{app}\_internal\api-ms-win-crt-*.dll"
Type: files; Name: "{app}\_internal\ucrtbase.dll"
Type: files; Name: "{app}\_internal\msvcp_win.dll"
Type: files; Name: "{app}\_internal\msvcp140.dll"
Type: files; Name: "{app}\_internal\msvcp140_*.dll"
Type: files; Name: "{app}\_internal\vcruntime140.dll"
Type: files; Name: "{app}\_internal\vcruntime140_*.dll"
Type: files; Name: "{app}\_internal\concrt140.dll"
Type: files; Name: "{app}\_internal\vcomp140.dll"
Type: files; Name: "{app}\_internal\vccorlib140.dll"
Type: files; Name: "{app}\_internal\PySide6\api-ms-win-core-*.dll"
Type: files; Name: "{app}\_internal\PySide6\api-ms-win-crt-*.dll"
Type: files; Name: "{app}\_internal\PySide6\ucrtbase.dll"
Type: files; Name: "{app}\_internal\PySide6\msvcp_win.dll"
Type: files; Name: "{app}\_internal\PySide6\msvcp140.dll"
Type: files; Name: "{app}\_internal\PySide6\msvcp140_*.dll"
Type: files; Name: "{app}\_internal\PySide6\vcruntime140.dll"
Type: files; Name: "{app}\_internal\PySide6\vcruntime140_*.dll"
Type: files; Name: "{app}\_internal\PySide6\concrt140.dll"
Type: files; Name: "{app}\_internal\PySide6\vcomp140.dll"
Type: files; Name: "{app}\_internal\PySide6\vccorlib140.dll"
Type: files; Name: "{app}\_internal\shiboken6\api-ms-win-core-*.dll"
Type: files; Name: "{app}\_internal\shiboken6\api-ms-win-crt-*.dll"
Type: files; Name: "{app}\_internal\shiboken6\ucrtbase.dll"
Type: files; Name: "{app}\_internal\shiboken6\msvcp_win.dll"
Type: files; Name: "{app}\_internal\shiboken6\msvcp140.dll"
Type: files; Name: "{app}\_internal\shiboken6\msvcp140_*.dll"
Type: files; Name: "{app}\_internal\shiboken6\vcruntime140.dll"
Type: files; Name: "{app}\_internal\shiboken6\vcruntime140_*.dll"
Type: files; Name: "{app}\_internal\shiboken6\concrt140.dll"
Type: files; Name: "{app}\_internal\shiboken6\vcomp140.dll"
Type: files; Name: "{app}\_internal\shiboken6\vccorlib140.dll"
[Icons]
Name: "{autoprograms}\Shadows way"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Shadows way"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,Shadows way}"; Flags: nowait postinstall skipifsilent
[Code]
function HasRequiredVCRuntime(): Boolean;
var
  Key: String;
  Installed, Major, Minor, Build, Revision: Cardinal;
begin
  Result := False;
  Key := 'Software\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';
  if not RegQueryDWordValue(HKLM64, Key, 'Installed', Installed) then Exit;
  if Installed <> 1 then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Major', Major) then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Minor', Minor) then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Bld', Build) then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Rbld', Revision) then Exit;
  if Major <> {#RequiredVCMajor} then
    Result := Major > {#RequiredVCMajor}
  else if Minor <> {#RequiredVCMinor} then
    Result := Minor > {#RequiredVCMinor}
  else if Build <> {#RequiredVCBuild} then
    Result := Build > {#RequiredVCBuild}
  else
    Result := Revision >= {#RequiredVCRevision};
end;

function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
begin
  Result := HasRequiredVCRuntime();
  if Result then Exit;
  Log('Required Visual C++ x64 runtime missing or older than required; setup stopped.');
  if WizardSilent() then Exit;
  if MsgBox(CustomMessage('VCRuntimeMissing'), mbConfirmation, MB_YESNO) = IDYES then
    if not ShellExec('open', 'https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist',
                     '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode) then
      MsgBox(CustomMessage('VCRuntimeOpenFailed'), mbError, MB_OK);
end;

procedure RemoveOwnedMenu(Root, Placeholder: String);
var
  Cmd, Expected: String;
begin
  Expected := '"' + ExpandConstant('{app}\{#AppExe}') + '" --folder "' + Placeholder + '/."';
  if RegQueryStringValue(HKCU, Root + '\command', '', Cmd) then
    if CompareText(Cmd, Expected) = 0 then
      RegDeleteKeyIncludingSubkeys(HKCU, Root);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Cmd, Expected: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    Expected := '"' + ExpandConstant('{app}\{#AppExe}') + '"';
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Shadows way', Cmd) then
      if CompareText(Cmd, Expected) = 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Shadows way');
    RemoveOwnedMenu('Software\Classes\Directory\shell\ShadowsWay', '%1');
    RemoveOwnedMenu('Software\Classes\Directory\Background\shell\ShadowsWay', '%V');
    { Keep all settings/history/undo data in AppData. Never remove user documents. }
  end;
end;
