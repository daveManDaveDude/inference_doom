@echo off
setlocal
title Astra 4 - Three million prime sieves
python "%~dp0race4.py" --workers 8 --rounds 1 --solo %*
if errorlevel 1 (
    echo Check the build, CPU support and Python 3.10 or newer.
    pause
    exit /b 1
)
pause
