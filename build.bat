@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv || exit /b 1
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m unittest discover -s tests -p "test_*.py" || exit /b 1
python build_exe.py || exit /b 1
echo EXE: dist\Shadows way 1.2.exe
if /I not "%~1"=="--no-pause" pause
exit /b 0
