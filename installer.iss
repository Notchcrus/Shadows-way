; Inno Setup 6.3+ (Unicode). Build the Windows x64 executable first.
#ifndef AppVersion
#define AppVersion "1.2"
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
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Files]
Source: "dist\Shadows way {#AppVersion}\Shadows way {#AppVersion}.exe"; DestDir: "{app}"; DestName: "{#AppExe}"; Flags: ignoreversion
Source: "dist\Shadows way {#AppVersion}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\Shadows way {#AppVersion}\Licenses\*"; DestDir: "{app}\Licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\Shadows way {#AppVersion}\BUILD_INFO.json"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Shadows way"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Shadows way"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,Shadows way}"; Flags: nowait postinstall skipifsilent
[Code]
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
