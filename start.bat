@echo off
rem Double-clic sous Windows : lance start.ps1 sans changer la politique du systeme.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
pause
