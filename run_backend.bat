@echo off
echo ========================================================
echo   Starting VERITY Backend (FastAPI on Port 8000)
echo ========================================================
set PYTHONPATH=%~dp0backend;%PYTHONPATH%
python start_backend.py
pause
