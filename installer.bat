@echo off
REM Telecharge Java, BRouter et les cartes du Nord de la France (environ 270 Mo)
cd /d "%~dp0"
python installer.py %*
pause
