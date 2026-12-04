@echo off
rem Startet Claude Code in diesem Ordner mit Remote Control (wie /rc ORDNERNAME).
rem Der Name kommt vom Ordner, in dem diese Datei liegt.
cd /d "%~dp0"
for %%I in ("%~dp0.") do set "ORDNER=%%~nxI"
title Claude - %ORDNER%
claude --remote-control "%ORDNER%" %*
if errorlevel 1 pause
