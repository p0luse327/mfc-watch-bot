@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% bot.py
pause
exit /b
:nopython
echo Python is not installed. Download it from https://www.python.org/downloads/
echo Tick "Add Python to PATH" during setup, then open this file again.
pause
