@echo off
echo ========================================================
echo   Starting VERITY Background Worker Process
echo ========================================================
set PYTHONPATH=%~dp0backend;%PYTHONPATH%
python start_worker.py
pause

