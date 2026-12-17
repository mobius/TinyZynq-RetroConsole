@echo off
setlocal
cd /d "%~dp0orbit_pad"
start "Orbit Control" pythonw.exe -B -X utf8 "%~dp0orbit_pad\studio.py"
