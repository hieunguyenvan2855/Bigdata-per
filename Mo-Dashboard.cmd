@echo off
if not exist "%~dp0dashboard.html" (
    echo Missing dashboard.html. See README.md.
    pause
    exit /b 1
)
start "" "%~dp0dashboard.html"
