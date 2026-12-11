; Feelprint installer script for Inno Setup 6.
; The release workflow passes the version and the staging folder:
;   ISCC.exe /DAppVersion=0.2.1 /DStageDir=<path to extracted portable folder> /O<dist folder> packaging\Feelprint.iss
; Pattern follows aitools templates/windows-installers/inno-win11-x64/setup.iss.

#ifndef AppVersion
  #define AppVersion "0.2.1"
#endif
#ifndef StageDir
  #define StageDir "..\build\installer-stage\Feelprint"
#endif

[Setup]
AppId={{8F2C1E4A-7B3D-4E5F-9A6B-1C2D3E4F5A6B}
AppName=Feelprint
AppVersion={#AppVersion}
AppPublisher=Sean Shaffer
DefaultDirName={autopf}\Feelprint
DefaultGroupName=Feelprint
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputBaseFilename=Feelprint-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Feelprint {#AppVersion}

[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Icons]
Name: "{group}\Feelprint"; Filename: "{app}\Feelprint.cmd"; WorkingDir: "{app}"
Name: "{autodesktop}\Feelprint"; Filename: "{app}\Feelprint.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Feelprint.cmd"; Description: "Run Feelprint now"; WorkingDir: "{app}"; Flags: postinstall skipifsilent unchecked shellexec
