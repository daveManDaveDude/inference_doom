@echo off
setlocal
title Astra 2 versus the original sieve
python "%~dp0rematch.py" --quick %*
if errorlevel 1 (
    echo Check the local build, CPU support and Python 3.10 or newer.
    pause
    exit /b 1
)
pause
