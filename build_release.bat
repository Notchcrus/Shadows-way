@echo off
setlocal
cd /d "%~dp0"
call build.bat --no-pause
if errorlevel 1 goto failed
.venv\Scripts\python.exe build_installer.py
if errorlevel 1 goto failed
echo.
echo Release: release\Shadows_way_1.2_Setup.exe
pause
exit /b 0
:failed
echo Build failed. See the error above.
pause
exit /b 1
