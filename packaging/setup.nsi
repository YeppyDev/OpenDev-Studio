Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "OpenDev Studio"
OutFile "studio.exe"
InstallDir "$LOCALAPPDATA\Programs\OpenDev Studio"
SetCompressor /SOLID lzma
VIProductVersion "0.4.0.1"
VIAddVersionKey "ProductName" "OpenDev Studio"
VIAddVersionKey "FileDescription" "OpenDev Studio per-user setup"
VIAddVersionKey "FileVersion" "0.4.0-preview.1"
VIAddVersionKey "LegalCopyright" "OpenDev Studio contributors"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenDevStudio"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION StartStudio
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "OpenDev Studio requires 64-bit Windows."
    Abort
  ${EndIf}
FunctionEnd

Section
  SetShellVarContext current
  SetOutPath "$INSTDIR\app"
  File "app\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\OpenDev Studio.lnk" "$INSTDIR\app\python.exe" '-B "$INSTDIR\app\studio.py"'
  CreateShortcut "$DESKTOP\OpenDev Studio.lnk" "$INSTDIR\app\python.exe" '-B "$INSTDIR\app\studio.py"'
  WriteRegStr HKCU "${REGKEY}" "DisplayName" "OpenDev Studio"
  WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "0.4.0-preview.1"
  WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
SectionEnd

Function StartStudio
  SetOutPath "$INSTDIR\app"
  Exec '"$INSTDIR\app\python.exe" -B "$INSTDIR\app\studio.py"'
FunctionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\OpenDev Studio.lnk"
  Delete "$DESKTOP\OpenDev Studio.lnk"
  !include "remove.nsh"
  RMDir "$INSTDIR\app"
  Delete "$INSTDIR\Uninstall.exe"
  DeleteRegKey HKCU "${REGKEY}"
  RMDir "$INSTDIR"
SectionEnd
