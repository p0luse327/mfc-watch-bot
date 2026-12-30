@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY goto nopython
echo A window with buttons will open now. Do not close this black window until it is done.
%PY% deploy.py
if errorlevel 1 pause
exit /b
:nopython
echo Python is not installed. Download it from https://www.python.org/downloads/
pause
