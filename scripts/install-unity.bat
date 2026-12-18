@echo off
rem ============================================================================
rem install-unity.bat: PRINT-ONLY guidance for Unity Hub and the Unity 6 editor.
rem Nothing is installed by this script.
rem ============================================================================

echo == Unity Hub and Unity 6000.6.12f1: guidance (print only) ==
echo.
echo 1. Unity Hub (run yourself if you want it):
echo     winget install --id Unity.UnityHub -e
echo.
echo 2. Editor, via the Unity Hub UI: Installs, then Install Editor, then 6000.6.12f1.
echo    Windows Build Support is not needed for batch rendering.
echo.
echo 3. Editor, via the Hub CLI (check the flags against your Hub version):
echo     "%ProgramFiles%\Unity Hub\Unity Hub.exe" -- --headless install --version 6000.6.12f1
echo.
echo Expected editor path: C:\Program Files\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe
echo Nothing was installed by this script.
exit /b 0
