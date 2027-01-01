@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto failed
)
".venv\Scripts\python.exe" -c "from PySide6 import QtWidgets" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install PySide6-Essentials || goto failed
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0cat.py"
exit /b

:failed
echo Could not start CatPet. Check Python and the installation output above.
pause
exit /b 1
