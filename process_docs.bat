@echo off
echo Processing documents...
py src/load_docs.py
py src/build_vectorstore.py
echo Done! You can now ask questions.
pause
