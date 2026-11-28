@echo off
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
set "REPORT="
for /f "delims=" %%P in ('"%PY%" scripts\setup_dashboard.py') do set "REPORT=%%P"
if not defined REPORT (
  echo Dashboard setup failed.
  pause
  exit /b 1
)
start "" "%REPORT%"
