@echo off
setlocal
cd /d "%~dp0"
call build.bat --no-pause
if errorlevel 1 goto failed
.venv-release\Scripts\python.exe build_installer.py
if errorlevel 1 goto failed
.venv-release\Scripts\python.exe stage_release.py
if errorlevel 1 goto failed
echo.
echo Release: release-assets\ (Portable ZIP, Setup EXE)
pause
exit /b 0
:failed
echo Build failed. See the error above.
pause
exit /b 1
