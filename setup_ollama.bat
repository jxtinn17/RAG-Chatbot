@echo off
echo Installing Ollama model...
ollama pull llama2
echo.
echo Testing Ollama...
ollama run llama2 "Hello, can you respond?"
echo.
echo Ollama setup complete! You can now run your chatbot.
echo.
echo To start the chatbot:
echo 1. ollama serve (in one terminal)
echo 2. python test_chat.py (to test)
echo 3. uvicorn src.app:app --reload --port 8000 (to run web app)
pause