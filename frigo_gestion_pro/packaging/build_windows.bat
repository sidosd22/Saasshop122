@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Create the virtual environment first: py -3.12 -m venv .venv
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
if errorlevel 1 exit /b 1
python -m pip install "PyInstaller>=6,<7"
if errorlevel 1 exit /b 1
python -m PyInstaller --clean --noconfirm packaging\FrigoManager.spec
if errorlevel 1 exit /b 1
echo Build complete: dist\FrigoManager\FrigoManager.exe
endlocal
