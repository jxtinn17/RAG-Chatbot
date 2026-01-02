# src/utils.py
import os
from typing import List
from pypdf import PdfReader
from docx import Document

def load_txt_file(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def load_pdf_file(path: str) -> str:
    text = []
    reader = PdfReader(path)
    for page in reader.pages:
        text.append(page.extract_text() or "")
    return "\n".join(text)

def load_docx_file(path: str) -> str:
    doc = Document(path)
    text = []
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text.append(paragraph.text)
    return "\n".join(text)

def load_documents_from_dir(data_dir: str = None) -> List[dict]:
    """
    Returns list of dicts: {"id": filename, "text": content}
    """
    if data_dir is None:
        # Get absolute path to data directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        data_dir = os.path.join(os.path.dirname(script_dir), "data")
    
    docs = []
    for fname in os.listdir(data_dir):
        path = os.path.join(data_dir, fname)
        if os.path.isdir(path):
            continue
        
        try:
            if fname.lower().endswith(".txt"):
                text = load_txt_file(path)
            elif fname.lower().endswith(".pdf"):
                text = load_pdf_file(path)
            elif fname.lower().endswith((".docx", ".doc")):
                text = load_docx_file(path)
            else:
                # Try to read as text fallback
                text = load_txt_file(path)
            
            if text.strip():
                docs.append({"id": fname, "text": text})
        except Exception as e:
            print(f"Failed to load {fname}: {e}")
            continue
    return docs
