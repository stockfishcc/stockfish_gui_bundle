; ============================================================================
; Stockfish Chess Bundle — Inno Setup installer script
;
; Builds a single EXE installer that includes:
;   - Stockfish chess engine
;   - Arena Chess GUI
;   - Cute Chess
;   - Tarrasch Chess GUI
;   - En Croissant
;   - SCID vs. PC
;   - Lucas Chess
;
; Build:
;   ISCC installer.iss /DAppVersion=1.0.0 /DStagingDir=..\build\staging /DOutputDir=..\build\output
; ============================================================================

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef StagingDir
  #define StagingDir "..\build\staging"
#endif
#ifndef OutputDir
  #define OutputDir "..\build\output"
#endif

[Setup]
AppId={{B8A3D5E1-4F2C-4A7B-9D6E-1C3F5A8B2D4E}
AppName=Stockfish Chess Bundle
AppVersion={#AppVersion}
AppPublisher=Stockfish Chess Bundle
AppPublisherURL=https://stockfishchess.org
AppSupportURL=https://github.com/official-stockfish/Stockfish
DefaultDirName={autopf}\Stockfish Chess Bundle
DefaultGroupName=Stockfish Chess Bundle
AllowNoIcons=yes
OutputDir={#OutputDir}
OutputBaseFilename=StockfishChessBundle-{#AppVersion}-Setup
SetupIconFile=setup_icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\uninstall.ico
LicenseFile=license.txt
PrivilegesRequired=admin
MinVersion=10.0
DisableProgramGroupPage=yes
WizardImageFile=wizard_image.bmp
WizardSmallImageFile=wizard_small_image.bmp

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Types]
Name: "full"; Description: "Full installation (all GUIs)"
Name: "compact"; Description: "Compact (engine + Cute Chess)"
Name: "custom"; Description: "Custom"; Flags: iscustom

[Components]
Name: "engine"; Description: "Stockfish Chess Engine (required)"; Types: full compact custom; Flags: fixed
Name: "arena"; Description: "Arena Chess GUI — classic feature-rich GUI"; Types: full
Name: "cutechess"; Description: "Cute Chess — lightweight and fast"; Types: full compact
Name: "tarrasch"; Description: "Tarrasch — beginner-friendly GUI"; Types: full
Name: "encroissant"; Description: "En Croissant — modern chess toolkit"; Types: full
Name: "scidvspc"; Description: "SCID vs. PC — powerful database tool"; Types: full
Name: "lucaschess"; Description: "Lucas Chess — chess training and playing program"; Types: full

[Files]
; Visual C++ Redistributable (required by Cute Chess)
Source: "{#StagingDir}\vcredist\vc_redist.x64.exe"; DestDir: "{tmp}"; Flags: ignoreversion deleteafterinstall

; Stockfish engine
Source: "{#StagingDir}\stockfish\*"; DestDir: "{app}\Stockfish"; Components: engine; Flags: ignoreversion recursesubdirs createallsubdirs

; Arena Chess GUI
Source: "{#StagingDir}\arena\*"; DestDir: "{app}\Arena"; Components: arena; Flags: ignoreversion recursesubdirs createallsubdirs

; Cute Chess
Source: "{#StagingDir}\cutechess\*"; DestDir: "{app}\CuteChess"; Components: cutechess; Flags: ignoreversion recursesubdirs createallsubdirs

; Tarrasch
Source: "{#StagingDir}\tarrasch\*"; DestDir: "{app}\Tarrasch"; Components: tarrasch; Flags: ignoreversion recursesubdirs createallsubdirs

; En Croissant (standalone installer — placed in bundle dir for user to run)
Source: "{#StagingDir}\encroissant\*"; DestDir: "{app}\EnCroissant"; Components: encroissant; Flags: ignoreversion recursesubdirs createallsubdirs

; SCID vs. PC (standalone installer — placed in bundle dir for user to run)
Source: "{#StagingDir}\scidvspc\*"; DestDir: "{app}\ScidVsPC"; Components: scidvspc; Flags: ignoreversion recursesubdirs createallsubdirs

; Lucas Chess (standalone installer — placed in bundle dir for user to run)
Source: "{#StagingDir}\lucaschess\*"; DestDir: "{app}\LucasChess"; Components: lucaschess; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start Menu — Engine
Name: "{group}\Stockfish Engine"; Filename: "{cmd}"; Parameters: "/k ""{app}\Stockfish\stockfish-windows-x86-64-avx2.exe"""; Components: engine; Comment: "Run Stockfish in console mode"

; Start Menu — GUIs
Name: "{group}\Arena Chess GUI"; Filename: "{app}\Arena\Arena.exe"; Components: arena; Comment: "Launch Arena Chess GUI"
Name: "{group}\Cute Chess"; Filename: "{app}\CuteChess\cutechess.exe"; Components: cutechess; Comment: "Launch Cute Chess"
Name: "{group}\Tarrasch Chess GUI"; Filename: "{app}\Tarrasch\Tarrasch.exe"; Components: tarrasch; Comment: "Launch Tarrasch Chess GUI"

; Desktop shortcuts
Name: "{autodesktop}\Arena Chess GUI"; Filename: "{app}\Arena\Arena.exe"; Components: arena; Tasks: desktopicons
Name: "{autodesktop}\Cute Chess"; Filename: "{app}\CuteChess\cutechess.exe"; Components: cutechess; Tasks: desktopicons
Name: "{autodesktop}\Tarrasch Chess GUI"; Filename: "{app}\Tarrasch\Tarrasch.exe"; Components: tarrasch; Tasks: desktopicons

; Uninstall
Name: "{group}\Uninstall Stockfish Chess Bundle"; Filename: "{uninstallexe}"

[Tasks]
Name: "desktopicons"; Description: "Create desktop shortcuts"; GroupDescription: "Additional options:"

[Run]
; Install Visual C++ Redistributable silently (required by Cute Chess)
Filename: "{tmp}\vc_redist.x64.exe"; Parameters: "/install /quiet /norestart"; StatusMsg: "Installing Visual C++ Redistributable..."; Flags: waituntilterminated; Check: VCRedistNeedsInstall
; Offer to launch En Croissant installer after main install
Filename: "{app}\EnCroissant\{code:GetEnCroissantInstaller}"; Description: "Install En Croissant"; Components: encroissant; Flags: postinstall shellexec skipifsilent nowait
; Offer to launch SCID vs. PC installer after main install
Filename: "{app}\ScidVsPC\{code:GetScidInstaller}"; Description: "Install SCID vs. PC"; Components: scidvspc; Flags: postinstall shellexec skipifsilent nowait unchecked
; Offer to launch Lucas Chess installer after main install
Filename: "{app}\LucasChess\{code:GetLucasChessInstaller}"; Description: "Install Lucas Chess"; Components: lucaschess; Flags: postinstall shellexec skipifsilent nowait unchecked

[Code]
function VCRedistNeedsInstall: Boolean;
var
  Major: Cardinal;
begin
  Result := True;
  if RegQueryDWordValue(HKLM, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Major', Major) then
    if Major >= 14 then
      Result := False;
end;

function GetEnCroissantInstaller(Param: String): String;
var
  FindRec: TFindRec;
begin
  Result := '';
  if FindFirst(ExpandConstant('{app}\EnCroissant\*.exe'), FindRec) then
  begin
    Result := FindRec.Name;
    FindClose(FindRec);
  end;
end;

function GetScidInstaller(Param: String): String;
var
  FindRec: TFindRec;
begin
  Result := '';
  if FindFirst(ExpandConstant('{app}\ScidVsPC\*.exe'), FindRec) then
  begin
    Result := FindRec.Name;
    FindClose(FindRec);
  end;
end;

function GetLucasChessInstaller(Param: String): String;
var
  FindRec: TFindRec;
begin
  Result := '';
  if FindFirst(ExpandConstant('{app}\LucasChess\*.exe'), FindRec) then
  begin
    Result := FindRec.Name;
    FindClose(FindRec);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  EngineIniPath: String;
  EngineDir: String;
begin
  if CurStep = ssPostInstall then
  begin
    { Create a helper file so users can easily find the engine path }
    EngineDir := ExpandConstant('{app}\Stockfish');
    EngineIniPath := ExpandConstant('{app}\stockfish-path.txt');
    SaveStringToFile(EngineIniPath,
      'Stockfish engine location:' + #13#10 +
      EngineDir + #13#10 + #13#10 +
      'Configure this path in your chess GUI engine settings.' + #13#10,
      False);
  end;
end;
