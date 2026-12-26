!macro NSIS_HOOK_POSTINSTALL
  nsExec::Exec '"$INSTDIR\stillvale.exe" --add-to-path'
  Pop $0
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  nsExec::Exec '"$INSTDIR\stillvale.exe" --remove-from-path'
  Pop $0
!macroend
