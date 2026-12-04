@echo off
cd /d "%~dp0"
call "%~dp0RunPython.cmd" "%~dp0feelprint.py" serve --open-browser %*
if errorlevel 1 pause
