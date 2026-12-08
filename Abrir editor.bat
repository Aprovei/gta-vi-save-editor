@echo off
cd /d "%~dp0"
if exist "dist\AmericasSaveEditor.exe" (
  start "" "dist\AmericasSaveEditor.exe"
  exit /b
)
python editor.py
if errorlevel 1 pause
