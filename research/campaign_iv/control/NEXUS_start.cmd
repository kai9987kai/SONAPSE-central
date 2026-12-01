@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0nexus_control.ps1" start
pause
