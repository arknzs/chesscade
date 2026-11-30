[Setup]
AppId=Chesscade.Desktop
AppName=Chesscade
AppVersion={#GameVersion}
DefaultDirName={localappdata}\Programs\Chesscade
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\build\package
OutputBaseFilename=Chesscade-Setup
SetupIconFile=..\src\chesscade.ico
UninstallDisplayIcon={app}\Chesscade.exe
Compression=none
WizardStyle=modern
DisableProgramGroupPage=yes
DisableWelcomePage=no

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\build\package\Chesscade.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\logo\*.png"; DestDir: "{app}\logo"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs
Source: "Setup-Encounters.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\Chesscade"; Filename: "{app}\Chesscade.exe"; WorkingDir: "{app}"
