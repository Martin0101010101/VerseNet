@echo off
echo.
echo  VerseNet API Server
echo  -------------------
echo  Starting FastAPI server on http://localhost:8000
echo  Press Ctrl+C to stop
echo.

cd /d "%~dp0"
pip install fastapi uvicorn[standard] neo4j --quiet

uvicorn src.cross_reference.api.server:app --reload --port 8000
