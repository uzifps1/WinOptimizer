; Instalador do WinOptimizer (Inno Setup 6) - gerado automaticamente pelo gerar_exe.bat
; Instala só para o usuário atual (não pede administrador na instalação; o programa
; continua pedindo administrador sozinho quando precisa).

#ifndef Versao
  #define Versao "0.68"
#endif

[Setup]
AppId={{7D3C2A41-5B8E-4F2A-9C6D-1E0B7A9F4C21}
AppName=WinOptimizer
AppVersion={#Versao}
AppPublisher=uzifps
AppPublisherURL=https://www.youtube.com/@uzifps1
DefaultDirName={localappdata}\Programs\WinOptimizer
DefaultGroupName=WinOptimizer
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=WinOptimizer_Setup
SetupIconFile=icone_winoptimizer.ico
UninstallDisplayIcon={app}\WinOptimizer.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "dist\WinOptimizer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\WinOptimizer"; Filename: "{app}\WinOptimizer.exe"
Name: "{group}\Desinstalar WinOptimizer"; Filename: "{uninstallexe}"
Name: "{userdesktop}\WinOptimizer"; Filename: "{app}\WinOptimizer.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\WinOptimizer.exe"; Description: "Abrir o WinOptimizer agora"; Flags: nowait postinstall skipifsilent
