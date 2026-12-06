@echo off
:: ============================================================================
:: Windows Context Restoration — Cartoon Series Pipeline
:: Restores Mac context, skills, and Hermes config on Windows.
:: Run this once after cloning the repo.
:: ============================================================================

echo == Step 1: Verify Python ==
python --version || (echo "Python not found — install from python.org first" && pause)

echo == Step 2: Install Python dependencies ==
pip install pyyaml requests

echo == Step 3: Install Unity Hub ==
winget install Unity.UnityHub 2>nul || echo "winget unavailable — download Unity Hub from unity.com"

echo == Step 4: Configure Hermes (free gemini provider, edge TTS) ==
hermes config set model.provider gemini
hermes config set model.default google/gemini-3.5-flash
hermes config set delegation.provider gemini
hermes config set delegation.model google/gemini-3.5-flash
hermes config set tts.provider edge

echo == Step 4b: Restore SOUL.md and SHARED-NOTES.md ==
set "TARGET_HERMES=%HERMES_HOME%"
if not defined TARGET_HERMES if exist "%LOCALAPPDATA%\hermes" set "TARGET_HERMES=%LOCALAPPDATA%\hermes"
if not defined TARGET_HERMES set "TARGET_HERMES=%USERPROFILE%\.hermes"
if not exist "%TARGET_HERMES%" mkdir "%TARGET_HERMES%"
copy /Y "%~dp0hermes\SOUL.md" "%TARGET_HERMES%\SOUL.md" >nul
copy /Y "%~dp0hermes\SHARED-NOTES.md" "%TARGET_HERMES%\SHARED-NOTES.md" >nul

echo == Step 5: Install Hermes skills ==
hermes skill install make-the-film remote-render-farm

echo == Step 6: Install Antigravity OAuth plugin + agy CLI + authenticate ==
call npx hermes-antigravity-oauth --yes || (hermes plugins install https://github.com/neerazz/hermes-antigravity-oauth --enable && hermes auth add antigravity-oauth)

echo == Step 7: Open Unity project ==
echo Open Unity Hub, click Add, select the unity/ folder in this repo.
echo Install Unity 6 LTS if prompted.

echo == Step 8: Style lock (do once per series) ==
echo In Unity, build one claymation-style frame: character, clay shader, lights, camera.
echo Save as Prefab + Scene. Commit to git.

echo == Step 9: Render first episode ==
scripts\build.bat 1

echo == Done — context restored ==
