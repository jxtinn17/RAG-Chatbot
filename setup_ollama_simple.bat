@echo off
echo Setting up Ollama for your chatbot...
echo.

echo Step 1: Installing llama2 model...
ollama pull llama2

echo.
echo Step 2: Testing Ollama...
echo Testing with a simple question...
ollama run llama2 "What is 2+2?"

echo.
echo Setup complete! Now run:
echo 1. ollama serve (in one terminal - keep it running)
echo 2. python test_chat.py (to test your chatbot)
echo.
pause