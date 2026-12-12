@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Python environment not found: .venv\Scripts\python.exe
    exit /b 1
)

".venv\Scripts\python.exe" "claude_code_toy.py" %*
