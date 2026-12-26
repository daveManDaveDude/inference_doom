@echo off
setlocal
title Astra 3 - Five-second prime sieve challenge
python "%~dp0challenge.py" --rounds 2 %*
if errorlevel 1 (
    echo Check CPU support, the local build and Python 3.10 or newer.
    pause
    exit /b 1
)
pause
