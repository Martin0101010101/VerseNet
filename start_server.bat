@echo off
echo Starting VerseNet API server...
echo.
echo Make sure Neo4j is running first!
echo.
cd /d %~dp0src\cross_reference\api
pip install fastapi uvicorn neo4j --quiet
uvicorn server:app --reload --port 8000
