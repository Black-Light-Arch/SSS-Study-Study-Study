@echo off
title SSS — Build Tool
echo.
echo  ======================================
echo   SSS — Study, Study and Study
echo   EXE Builder
echo  ======================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found.
    echo  Download from: https://python.org/downloads
    echo  Make sure to check "Add Python to PATH" during install.
    echo.
    pause & exit /b 1
)

echo  [1/4] Installing Python packages...
pip install pywebview pyinstaller --quiet --upgrade
if errorlevel 1 (
    echo  [ERROR] Could not install packages. Check your internet connection.
    pause & exit /b 1
)

echo  [2/4] Cleaning old builds...
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist

echo  [3/4] Building EXE (this takes 1-3 minutes)...
pyinstaller sss.spec --noconfirm
if errorlevel 1 (
    echo  [ERROR] Build failed. See error above.
    pause & exit /b 1
)

echo  [4/4] Done!
echo.
echo  ======================================
echo   Your app: dist\SSS-Study.exe
echo  ======================================
echo.
echo  Before running, make sure:
echo    1. Ollama is installed  (ollama.com)
echo    2. A model is downloaded:
echo         ollama pull mistral
echo.
echo  Then double-click: dist\SSS-Study.exe
echo.
pause
