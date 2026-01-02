@echo off
echo Starting chatbot server on http://localhost:8000
echo Press Ctrl+C to stop
echo.
python -m uvicorn src.app:app --reload --port 8000
pause