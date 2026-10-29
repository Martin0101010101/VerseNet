@echo off
echo.
echo  VerseNet API Server
echo  -------------------
echo  Starting FastAPI server on http://localhost:8000
echo  Press Ctrl+C to stop
echo.

cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  set "PYTHON=.venv\Scripts\python.exe"
) else (
  set "PYTHON=python"
)

%PYTHON% -m uvicorn src.cross_reference.api.server:app --reload --port 8000
