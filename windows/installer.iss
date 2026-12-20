; Inno Setup script for Sonos Jukebox (built by .github/workflows/windows.yml)

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6F2C9A41-5B7E-4D2A-9C3F-1E8B7A5D4C21}
AppName=Sonos Jukebox
AppVersion={#AppVersion}
AppPublisher=simono5
AppPublisherURL=https://github.com/simono5/sonos-jukebox
AppSupportURL=https://github.com/simono5/sonos-jukebox/issues
DefaultDirName={autopf}\Sonos Jukebox
DefaultGroupName=Sonos Jukebox
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=SonosJukebox-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\SonosJukebox.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force
LicenseFile=..\LICENSE

[Tasks]
Name: "startup"; Description: "Start the jukebox when Windows starts"; GroupDescription: "Options:"
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Options:"; Flags: unchecked

[Files]
Source: "..\dist\SonosJukebox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Sonos Jukebox"; Filename: "{app}\SonosJukebox.exe"
Name: "{group}\Uninstall Sonos Jukebox"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Sonos Jukebox"; Filename: "{app}\SonosJukebox.exe"; Tasks: desktopicon
Name: "{commonstartup}\Sonos Jukebox"; Filename: "{app}\SonosJukebox.exe"; Parameters: "--quiet"; Tasks: startup

[Run]
; let phones on the home network reach the jukebox, and let it find the Sonos speakers
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Sonos Jukebox"""; Flags: runhidden; StatusMsg: "Setting up the firewall..."
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Sonos Jukebox"" dir=in action=allow program=""{app}\SonosJukebox.exe"" profile=private,domain enable=yes"; Flags: runhidden
Filename: "{app}\SonosJukebox.exe"; Description: "Start Sonos Jukebox now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM SonosJukebox.exe"; Flags: runhidden; RunOnceId: "StopJukebox"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Sonos Jukebox"""; Flags: runhidden; RunOnceId: "RemoveFirewall"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  { stop a running copy before files are replaced during an upgrade }
  if CurStep = ssInstall then
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM SonosJukebox.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
