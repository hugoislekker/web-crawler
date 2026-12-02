@echo off
rem Dubbelklik op dit bestand om de spin te starten.
cd /d "%~dp0"
echo De spin start op http://localhost:8000 ...
echo Sluit dit venster om de spin te stoppen.
".venv\Scripts\python.exe" spin.py
pause
