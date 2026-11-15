@echo off
rem One-command dev start: dev.cmd  (extra flags are passed on, e.g. dev.cmd -Reset)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\dev.ps1" %*
