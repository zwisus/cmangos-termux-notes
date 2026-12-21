@echo off
setlocal
set "APP_DIR=%~dp0"
cd /d "%APP_DIR%"

rem Double-click this file to open the GUI without a console window.
where pyw >nul 2>nul
if not errorlevel 1 (
    start "" pyw -3 "%APP_DIR%cmangos_gui.pyw"
    exit /b 0
)
where pythonw >nul 2>nul
if not errorlevel 1 (
    start "" pythonw "%APP_DIR%cmangos_gui.pyw"
    exit /b 0
)
if exist "%LocalAppData%\Programs\Python\Python314\pythonw.exe" (
    start "" "%LocalAppData%\Programs\Python\Python314\pythonw.exe" "%APP_DIR%cmangos_gui.pyw"
    exit /b 0
)
where python >nul 2>nul
if not errorlevel 1 (
    start "" python "%APP_DIR%cmangos_gui.pyw"
    exit /b 0
)

echo Python 3.10+ was not found. Install Python with tkinter, then run:
echo     python -m pip install paramiko
pause
