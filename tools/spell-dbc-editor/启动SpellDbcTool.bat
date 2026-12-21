@echo off
rem ---------------------------------------------------------------
rem  Launch SpellDbcTool (spell_template -> Spell.dbc -> patch MPQ)
rem ---------------------------------------------------------------
cd /d "%~dp0"
where pyw >nul 2>&1
if not errorlevel 1 (
    start "" pyw -3 "%~dp0SpellDbcTool.pyw"
    exit /b 0
)
where py >nul 2>&1
if not errorlevel 1 (
    start "" py -3 "%~dp0SpellDbcTool.pyw"
    exit /b 0
)
where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw "%~dp0SpellDbcTool.pyw"
    exit /b 0
)
echo Python 3 not found. Please install Python 3 (with tkinter) first.
pause
exit /b 1
