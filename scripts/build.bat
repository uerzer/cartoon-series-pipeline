@echo off
setlocal EnableExtensions EnableDelayedExpansion
rem ============================================================================
rem build.bat ^<episode^> [shots template]
rem Full pipeline for one episode, run from the repo root:
rem   1. shot_manifest.py   -> builds\eNN\manifest.json
rem   2. validate_manifest  -> stops on failure
rem   3. unity_mcp.py       -> Unity renders each shot into its output_dir
rem   4. assemble.py        -> builds\eNN\episode_NN.mp4 (+ soundtrack.wav if present)
rem Stops at the first failing step.
rem ============================================================================

cd /d "%~dp0.."

if "%~1"=="" (
    echo Usage: scripts\build.bat EPISODE [SHOTS_TEMPLATE]
    echo Example: scripts\build.bat 1
    exit /b 1
)

rem Episode: digits only, 1 or 2 digits, zero-padded to 2 for paths.
echo(%~1| findstr /r "^[0-9][0-9]*$" >nul
if errorlevel 1 (
    echo ERROR: episode must be a number, got "%~1"
    exit /b 1
)
set "EP=%~1"
if "%EP:~2%"=="" if "%EP:~1,1%"=="" set "EP=0%EP%"
if not "%EP:~2%"=="" (
    echo ERROR: episode must be 1 or 2 digits, got "%~1"
    exit /b 1
)
set /a "EPN=1%EP%-100"
if !EPN! LSS 1 (
    echo ERROR: episode must be between 1 and 99
    exit /b 1
)

set "SHOTS=%~2"
if "%SHOTS%"=="" set "SHOTS=templates\shot_manifest.json"
if not exist "%SHOTS%" (
    echo ERROR: shots template not found: %SHOTS%
    exit /b 1
)

set "OUT=builds\e%EP%"
set "MANIFEST=%OUT%\manifest.json"
set "MP4=%OUT%\episode_%EP%.mp4"
if not exist "%OUT%" mkdir "%OUT%"
if errorlevel 1 exit /b 1

echo == [1/4] Shot manifest: episode %EPN% from %SHOTS% ==
python pipeline\shot_manifest.py --episode %EPN% --shots "%SHOTS%" --output "%MANIFEST%"
if errorlevel 1 goto :fail

echo == [2/4] Validate manifest ==
python pipeline\validate_manifest.py "%MANIFEST%"
if errorlevel 1 goto :fail

echo == [3/4] Render shots in Unity ==
python pipeline\unity_mcp.py --manifest "%MANIFEST%"
if errorlevel 1 goto :fail

echo == [4/4] Assemble MP4 ==
set "AUDIO_ARG="
if exist "%OUT%\soundtrack.wav" set "AUDIO_ARG=--audio %OUT%\soundtrack.wav"
python pipeline\assemble.py --manifest "%MANIFEST%" --output "%MP4%" %AUDIO_ARG%
if errorlevel 1 goto :fail

echo == Done: %MP4% ==
exit /b 0

:fail
echo ERROR: build failed for episode %EP%. See the step above.
exit /b 1
