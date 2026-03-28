[Setup]
AppId={{D0F4E8D5-7FA0-4D8C-B26E-2FC9A7B503AA}
AppName=Smart Eye
AppVersion=1.0.0
DefaultDirName={autopf}\Smart Eye
DefaultGroupName=Smart Eye
OutputDir=dist
OutputBaseFilename=smart-eye-setup
Compression=lzma
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern

[Files]
Source: "dist\smart-eye.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Smart Eye"; Filename: "{app}\smart-eye.exe"
Name: "{autodesktop}\Smart Eye"; Filename: "{app}\smart-eye.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop icon"; GroupDescription: "Additional icons:"; Flags: unchecked

[Run]
Filename: "{app}\smart-eye.exe"; Description: "Launch Smart Eye"; Flags: nowait postinstall skipifsilent
