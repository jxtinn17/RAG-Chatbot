@echo off
cd /d c:\Users\91636\OneDrive\Desktop\chatbot_project
c:\Users\91636\AppData\Local\Programs\Python\Python313\python.exe src\load_docs.py
c:\Users\91636\AppData\Local\Programs\Python\Python313\python.exe src\build_vectorstore.py
c:\Users\91636\AppData\Local\Programs\Python\Python313\python.exe -m uvicorn src.app:app --reload --port 8000
