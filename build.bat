@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv-release || exit /b 1
call .venv-release\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m unittest discover -s tests -p "test_*.py" || exit /b 1
python build_exe.py || exit /b 1
python prepare_distribution.py || exit /b 1
for /f "delims=" %%V in ('python -c "from features12 import VERSION; print(VERSION)"') do echo EXE: dist\Shadows way %%V\Shadows way %%V.exe
if /I not "%~1"=="--no-pause" pause
exit /b 0
