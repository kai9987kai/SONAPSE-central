@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0nexus_control.ps1" disable-autostart
pause
