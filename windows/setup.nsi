Unicode true
!include MUI2.nsh
!include WinVer.nsh
!ifndef OUT
!define OUT "BatteryCursor-Setup.exe"
!endif
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BatteryCursor"
Name "Battery Cursor"
OutFile "${OUT}"
RequestExecutionLevel user
SetCompressor /SOLID lzma
InstallDir "$LOCALAPPDATA\Programs\BatteryCursor"
VIProductVersion 0.1.0.0
VIAddVersionKey ProductName "Battery Cursor"
VIAddVersionKey FileDescription "Battery Cursor Setup"
VIAddVersionKey FileVersion "0.1.0"
VIAddVersionKey LegalCopyright ""
!define MUI_ICON "gen/Yellow.ico"
!define MUI_UNICON "gen/Yellow.ico"
!define MUI_WELCOMEPAGE_TITLE "Battery Cursor"
!define MUI_WELCOMEPAGE_TEXT "Your mouse cursor will show the battery percent, charging or not:$\r$\n$\r$\nWhite: 50% or more$\r$\nYellow: 20% to 49%$\r$\nRed: below 20%$\r$\n$\r$\nIt starts with Windows. When you turn it off or remove it, your old cursor comes back.$\r$\n$\r$\nNo admin password is needed."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\BatteryCursor.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Start Battery Cursor now"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "Battery Cursor needs Windows 10 or 11." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Section
  ; an older copy: stop it and bring the old cursor back before changing files
  ${If} ${FileExists} "$INSTDIR\BatteryCursor.exe"
    ExecWait '"$INSTDIR\BatteryCursor.exe" /restore' $0
    ${If} $0 <> 0
      MessageBox MB_ICONSTOP "Battery Cursor is still running. Turn it off from its icon near the clock, then try again." /SD IDOK
      Abort
    ${EndIf}
  ${EndIf}
  SetOutPath "$INSTDIR"
  File "${EXE}"
  File /r "gen/cursors"
  SetOverwrite off
  File settings.ini
  SetOverwrite on
  WriteUninstaller "$INSTDIR\uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Battery Cursor.lnk" "$INSTDIR\BatteryCursor.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "BatteryCursor" '"$INSTDIR\BatteryCursor.exe" /startup'
  WriteRegStr HKCU "${UNKEY}" DisplayName "Battery Cursor"
  WriteRegStr HKCU "${UNKEY}" DisplayVersion "0.1.0"
  WriteRegStr HKCU "${UNKEY}" DisplayIcon "$INSTDIR\BatteryCursor.exe"
  WriteRegStr HKCU "${UNKEY}" InstallLocation "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" UninstallString '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" QuietUninstallString '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" NoModify 1
  WriteRegDWORD HKCU "${UNKEY}" NoRepair 1
  SectionGetSize 0 $0
  WriteRegDWORD HKCU "${UNKEY}" EstimatedSize $0
SectionEnd

Section Uninstall
  ExecWait '"$INSTDIR\BatteryCursor.exe" /restore' $0
  ${If} $0 <> 0
    MessageBox MB_ICONSTOP "Battery Cursor is still running. Turn it off from its icon near the clock, then try again." /SD IDOK
    Abort
  ${EndIf}
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "BatteryCursor"
  DeleteRegKey HKCU "${UNKEY}"
  DeleteRegKey HKCU "Software\BatteryCursor"
  Delete "$SMPROGRAMS\Battery Cursor.lnk"
  RMDir /r "$INSTDIR\cursors"
  Delete "$INSTDIR\BatteryCursor.exe"
  Delete "$INSTDIR\settings.ini"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
