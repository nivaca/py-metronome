; py-metronome, a metronome with accents, subdivisions and tap tempo.
; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;
; This program is free software: you can redistribute it and/or modify it
; under the terms of the GNU General Public License as published by the
; Free Software Foundation, either version 3 of the License, or (at your
; option) any later version. This program is distributed WITHOUT ANY
; WARRANTY; see the LICENSE.txt file, or <https://www.gnu.org/licenses/>.
;
; El instalador de py-metronome para Windows, hecho con Inno Setup 6.
; tools/bundle-installer.py arma la carpeta SourceDir (python\, con
; py-metronome dentro, py-metronome.ico, py-metronome.cmd, LICENSE.txt) y
; corre ISCC con /D para cada valor:
;
;   ISCC /DAppVersion=0.1.0 /DFileVersion=0.1.0.0 /DSourceDir=... \
;        /DOutputDir=... /DOutputName=... py-metronome.iss
;
; Instala para el usuario (sin permisos de administrador) o para todos,
; según se elija al empezar (o /CURRENTUSER, /ALLUSERS). Silencioso:
; /VERYSILENT /SUPPRESSMSGBOXES [/TASKS="desktopicon,path"].
; El metrónomo no abre archivos: no hay asociaciones ni «Abrir con».

#ifndef AppVersion
  #error Give the version: ISCC /DAppVersion=... (tools/bundle-installer.py does)
#endif
#ifndef FileVersion
  #define FileVersion AppVersion + ".0.0"
#endif
#ifndef SourceDir
  #define SourceDir "image"
#endif
#ifndef OutputDir
  #define OutputDir "."
#endif
#ifndef OutputName
  #define OutputName "py-metronome-" + AppVersion + "-windows-x64-setup"
#endif

[Setup]
; (no cambiar nunca: así Windows reconoce las versiones como un programa)
AppId={{05A006A4-5796-43BB-A792-0BCC0BCAE7CE}
AppName=py-metronome
AppVersion={#AppVersion}
AppVerName=py-metronome {#AppVersion}
AppPublisher=Nicolas Vaughan
AppPublisherURL=https://github.com/nivaca/py-metronome
AppSupportURL=https://github.com/nivaca/py-metronome/issues
AppUpdatesURL=https://github.com/nivaca/py-metronome/releases
AppContact=nicolasvaughan@proton.me
AppCopyright=Copyright (C) 2026 Nicolas Vaughan
AppComments=A metronome with accents, subdivisions and tap tempo. GPL-3.0-or-later.
VersionInfoVersion={#FileVersion}
VersionInfoDescription=py-metronome setup
VersionInfoProductName=py-metronome
VersionInfoProductVersion={#FileVersion}
VersionInfoProductTextVersion={#AppVersion}
DefaultDirName={autopf}\py-metronome
DefaultGroupName=py-metronome
DisableProgramGroupPage=yes
LicenseFile={#SourceDir}\LICENSE.txt
; Per user by default; the first page offers to install for everyone
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile={#SourceDir}\py-metronome.ico
UninstallDisplayIcon={app}\py-metronome.ico
UninstallDisplayName=py-metronome {#AppVersion}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; (the PATH changes: Windows tells the programs that start later)
ChangesEnvironment=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
english.Comment=A metronome with accents, subdivisions and tap tempo
spanish.Comment=Un metrónomo con acentos, subdivisiones y tempo marcado a golpes
english.TaskPath=Add the py-metronome command to the PATH (for the terminal and the command line)
spanish.TaskPath=Añadir la orden py-metronome al PATH (para la terminal y la línea de comandos)
english.GroupOther=Other tasks:
spanish.GroupOther=Otras tareas:

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "path"; Description: "{cm:TaskPath}"; GroupDescription: "{cm:GroupOther}"

[InstallDelete]
; Lo de la versión anterior, para que no queden archivos que ya no son del
; programa (la configuración del usuario está en otra parte)
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\py-metronome"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s -m py_metronome"; WorkingDir: "{%USERPROFILE}"; IconFilename: "{app}\py-metronome.ico"; Comment: "{cm:Comment}"
Name: "{autodesktop}\py-metronome"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s -m py_metronome"; WorkingDir: "{%USERPROFILE}"; IconFilename: "{app}\py-metronome.ico"; Comment: "{cm:Comment}"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-s -m py_metronome"; WorkingDir: "{%USERPROFILE}"; Description: "{cm:LaunchProgram,py-metronome}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; (the bytecode Python writes while it runs, if it could)
Type: filesandordirs; Name: "{app}\python"
Type: dirifempty; Name: "{app}"

[Code]
{ El PATH del usuario, o el de todos si se instala para todos }
function EnvironmentRoot: Integer;
begin
  if IsAdminInstallMode then
    Result := HKEY_LOCAL_MACHINE
  else
    Result := HKEY_CURRENT_USER;
end;

function EnvironmentKey: String;
begin
  if IsAdminInstallMode then
    Result := 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
  else
    Result := 'Environment';
end;

{ The PATH without the folder DIR (in any case, with or without a final \) }
function PathWithout(Paths, Dir: String): String;
var
  Rest, Entry: String;
  P: Integer;
begin
  Result := '';
  Rest := Paths + ';';
  while Length(Rest) > 0 do
  begin
    P := Pos(';', Rest);
    Entry := Copy(Rest, 1, P - 1);
    Delete(Rest, 1, P);
    { (las entradas vacías también se van) }
    if (Entry <> '') and (CompareText(RemoveBackslashUnlessRoot(Entry), RemoveBackslashUnlessRoot(Dir)) <> 0) then
    begin
      if Result <> '' then
        Result := Result + ';';
      Result := Result + Entry;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Paths: String;
begin
  { La carpeta del programa, al final del PATH, una sola vez }
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('path') then
  begin
    if not RegQueryStringValue(EnvironmentRoot, EnvironmentKey, 'Path', Paths) then
      Paths := '';
    Paths := PathWithout(Paths, ExpandConstant('{app}'));
    if Paths <> '' then
      Paths := Paths + ';';
    RegWriteExpandStringValue(EnvironmentRoot, EnvironmentKey, 'Path', Paths + ExpandConstant('{app}'));
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Paths: String;
begin
  { Out of the PATH, if it was put there }
  if CurUninstallStep = usPostUninstall then
    if RegQueryStringValue(EnvironmentRoot, EnvironmentKey, 'Path', Paths) then
      if PathWithout(Paths, ExpandConstant('{app}')) <> Paths then
        RegWriteExpandStringValue(EnvironmentRoot, EnvironmentKey, 'Path', PathWithout(Paths, ExpandConstant('{app}')));
end;
