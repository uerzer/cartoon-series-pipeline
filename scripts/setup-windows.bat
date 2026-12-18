@echo off
setlocal EnableExtensions
rem ============================================================================
rem setup-windows.bat: one-time Windows setup check for the cartoon pipeline.
rem Installs only the Python requirements. Everything else is checked or
rem printed for you to run yourself. No sign-ins, no winget installs.
rem ============================================================================

cd /d "%~dp0.."
echo == Cartoon pipeline: Windows setup ==
echo.

echo == 1. Python ==
where python >nul 2>nul
if errorlevel 1 (
    echo   MISSING: python is not on PATH.
    echo   Install Python 3.12 or newer from python.org and tick "Add python.exe to PATH".
    exit /b 1
)
python --version

echo.
echo == 2. Python dependencies ==
if exist "pipeline\requirements.txt" (
    python -m pip install -r pipeline\requirements.txt
    if errorlevel 1 (
        echo   ERROR: pip install failed.
        exit /b 1
    )
) else (
    echo   pipeline\requirements.txt not found yet. Skipping pip install.
)

echo.
echo == 3. FFmpeg ==
where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo   MISSING: ffmpeg is not on PATH. Not installed by this script.
    echo   Suggested command, run it yourself if you want it:
    echo     winget install Gyan.FFmpeg
) else (
    echo   OK
)

echo.
echo == 4. Unity 6 editor ==
set "UNITY_EXE=C:\Program Files\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe"
if exist "%UNITY_EXE%" (
    echo   OK: %UNITY_EXE%
) else (
    echo   MISSING: %UNITY_EXE%
    echo   Install it with Unity Hub. See scripts\install-unity.bat for guidance.
)
if exist "unity\ProjectSettings\ProjectVersion.txt" (
    echo   Unity project: OK ^(unity\ProjectSettings\ProjectVersion.txt^)
) else (
    echo   Unity project: MISSING unity\ProjectSettings\ProjectVersion.txt
)

echo.
echo == 5. Open the Unity project (manual, in Unity Hub) ==
echo   a. Unity Hub: Projects, then Add, then Add project from disk.
echo   b. Select the folder: %CD%\unity
echo   c. Open it with Unity 6000.6.12f1. Let Unity resolve the packages.
echo   d. Style lock: build the clay shader, materials, sets and scenes, then commit them.

echo.
echo == 6. Hermes agent (optional, print only) ==
echo   This script does not change Hermes or sign in to anything. If you want the saved
echo   config applied, run these yourself:
echo     hermes config set model.provider gemini
echo     hermes config set model.default google/gemini-3.5-flash
echo     hermes config set delegation.provider gemini
echo     hermes config set delegation.model google/gemini-3.5-flash
echo     hermes config set tts.provider edge
echo   Antigravity OAuth needs your own account login. Run it yourself if you want it.

echo.
echo == Setup check finished. Render an episode with: scripts\build.bat 1 ==
exit /b 0
