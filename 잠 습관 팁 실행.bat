@echo off
rem Sleep-tips launcher. Double-click this file to start the web page.
rem It runs app.py with Python, and the browser opens by itself.
rem To stop the web page, close this window.
title Sleep Tips
cd /d "%~dp0"
python app.py
if %errorlevel%==9009 py app.py
if errorlevel 1 pause
