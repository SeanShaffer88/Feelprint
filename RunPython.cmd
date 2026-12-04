@echo off
setlocal
set "FEELPRINT_RUNTIME=python.exe"
if exist "%LocalAppData%\Programs\Python\Python314\python.exe" set "FEELPRINT_RUNTIME=%LocalAppData%\Programs\Python\Python314\python.exe"
if exist "C:\Python315\python.exe" set "FEELPRINT_RUNTIME=C:\Python315\python.exe"
if defined FEELPRINT_PYTHON set "FEELPRINT_RUNTIME=%FEELPRINT_PYTHON%"
"%FEELPRINT_RUNTIME%" %*
exit /b %errorlevel%
