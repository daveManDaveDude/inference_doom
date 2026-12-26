@echo off
setlocal
title Astra versus CokieMiner
python "%~dp0race.py" --quick %*
if errorlevel 1 (
    echo Check the build and Python 3.10 or newer on this Ryzen.
    pause
    exit /b 1
)
pause
