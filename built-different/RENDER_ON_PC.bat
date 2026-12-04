@echo off
rem  Double-click to render BUILT DIFFERENT on this PC's NVIDIA graphics card, then make the film and the PowerPoint.
rem  Safe to close at any time: run it again and it carries on from the next unfinished frame.
rem    RENDER_ON_PC.bat                  hd quality (1080p), all 18 shots
rem    RENDER_ON_PC.bat final            another quality: hd, final or preview
rem    RENDER_ON_PC.bat hd s17 s18       only some shots (the film uses the animatic for the rest)
rem  Needs Blender 5.2 (blender.org) and the internet once, to fetch the helpers (Pillow, python-pptx, ffmpeg).
rem  Guide: RENDER_ON_PC.md
setlocal
cd /d "%~dp0"
title BUILT DIFFERENT - render
set "Q=%~1"
set "ARGS=%*"
if "%Q%"=="" (set "Q=hd" & set "ARGS=hd")

rem ---- find Blender: BLENDER=..., the usual install folders, a blender folder unzipped here, or blender on the PATH
if defined BLENDER if exist "%BLENDER%" goto have_blender
set "BLENDER="
rem the last match wins: prefer 5.2, the version the film was made with
for %%v in (5.5 5.4 5.3 5.2) do if exist "%ProgramFiles%\Blender Foundation\Blender %%v\blender.exe" set "BLENDER=%ProgramFiles%\Blender Foundation\Blender %%v\blender.exe"
if defined BLENDER goto have_blender
for /d %%d in ("%~dp0blender-*" "%~dp0..\blender-*" "%USERPROFILE%\Downloads\blender-*") do if exist "%%~d\blender.exe" set "BLENDER=%%~d\blender.exe"
if defined BLENDER goto have_blender
for /f "delims=" %%p in ('where blender.exe 2^>nul') do if not defined BLENDER set "BLENDER=%%p"
if defined BLENDER goto have_blender
echo.
echo Blender 5.2 was not found. Install it from https://www.blender.org/download/lts/
echo or drag blender.exe into this window and press Enter.
set /p "BLENDER=blender.exe: "
if not defined BLENDER goto fail
set "BLENDER=%BLENDER:"=%"
if exist "%BLENDER%" goto have_blender
echo Not found: "%BLENDER%"
goto fail
:have_blender
echo Blender: %BLENDER%

rem ---- Blender's own Python runs the tools, so nothing else needs installing
for %%b in ("%BLENDER%") do set "BDIR=%%~dpb"
set "PY="
for /d %%d in ("%BDIR%*") do if exist "%%~d\python\bin\python.exe" set "PY=%%~d\python\bin\python.exe"
if defined PY goto have_py
echo Blender's own Python was not found next to "%BLENDER%".
goto fail
:have_py

rem ---- graphics card
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader 2>nul || echo WARNING: no NVIDIA card or driver found. Rendering would use the processor and take days.

rem ---- helpers, once (about 100 MB, into tools\_pylib)
set "PYTHONPATH=%~dp0tools\_pylib"
set "PYTHONUTF8=1"
"%PY%" -c "import PIL, pptx, imageio_ffmpeg" >nul 2>&1 && goto have_helpers
echo Fetching the helpers (Pillow, python-pptx, ffmpeg), once...
"%PY%" -m pip --version >nul 2>&1 || "%PY%" -m ensurepip --user >nul 2>&1
"%PY%" -m pip install --quiet --disable-pip-version-check --upgrade --target "%~dp0tools\_pylib" pillow python-pptx imageio-ffmpeg
if errorlevel 1 (echo Could not fetch the helpers. Check the internet connection and run this again. & goto fail)
:have_helpers

rem ---- render (resumable), then the film and the deck
echo.
"%PY%" tools\render_film.py %ARGS%
if errorlevel 1 goto fail
echo.
echo Making the film...
"%PY%" tools\edit_film.py %Q% anim draft --size=1920x1080 --crf=18 --out=renders\film\built_different_%Q%.mp4
if errorlevel 1 goto fail
echo Making the PowerPoint...
"%PY%" tools\make_pptx.py --video=renders\film\built_different_%Q%.mp4 --out=Class-8-I-Assembly-%Q%.pptx
if errorlevel 1 goto fail
echo.
echo Done:
echo   %~dp0renders\film\built_different_%Q%.mp4
echo   %~dp0Class-8-I-Assembly-%Q%.pptx
start "" explorer /select,"%~dp0Class-8-I-Assembly-%Q%.pptx"
pause
exit /b 0

:fail
echo.
echo Stopped. Read the message above. Running this file again carries on where it left off.
pause
exit /b 1
