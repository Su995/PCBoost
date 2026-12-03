; PCBoost 安装包脚本（Inno Setup 6）
#define AppName "PCBoost"
#define AppNameCN "PCBoost 性能优化"
#define AppVer "1.0.0"
#define AppExe "PCBoost.exe"

[Setup]
AppId={{8C1E4B52-7A3D-4F6B-9C21-5E0A7D3B1F84}
AppName={#AppNameCN}
AppVersion={#AppVer}
AppVerName={#AppNameCN} {#AppVer}
AppPublisher=本地自用
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppNameCN}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=PCBoost-Setup-{#AppVer}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Languages]
Name: "chs"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"; Flags: checkedonce

[Files]
Source: "dist\PCBoost.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppNameCN}"; Filename: "{app}\{#AppExe}"
Name: "{group}\卸载 {#AppNameCN}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppNameCN}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
; 必须带 shellexec：新版 Inno Setup 默认用原始用户的非提权令牌 CreateProcess，
; 而 PCBoost.exe 内嵌了 requireAdministrator 清单，直接 CreateProcess 会报
; ERROR_ELEVATION_REQUIRED (740)。走 ShellExecuteEx 会尊重 exe 自己的清单，
; 由系统弹 UAC 提权，不会失败。
Filename: "{app}\{#AppExe}"; Description: "立即启动 {#AppNameCN}"; Flags: shellexec nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
// 安装前提示：本程序需要读取硬件传感器
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
