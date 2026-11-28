@echo off
setlocal
where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0diagnostics\inventory_pc.py"
) else (
    python "%~dp0diagnostics\inventory_pc.py"
)
if errorlevel 1 (
    echo.
    echo Inventory could not start. Install Python 3.10 or newer for Windows with Tcl/Tk.
    pause
    exit /b 1
)
