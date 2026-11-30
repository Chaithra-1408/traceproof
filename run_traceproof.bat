@echo off
title TraceProof - Digital Evidence Blockchain Server
cd /d "%~dp0"

echo =====================================================================
echo TraceProof - The Truth Behind Digital Evidence
echo Initializing Forensic Blockchain Node & Web Server...
echo =====================================================================
echo.

start "" "http://127.0.0.1:5000"

python app.py

pause
