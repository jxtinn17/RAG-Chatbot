# src/load_docs.py
from typing import List
import os
import json
import sys

# Handle both relative and absolute imports
try:
    from .utils import load_documents_from_dir
except ImportError:
    from utils import load_documents_from_dir

CHUNK_SIZE = 2000
CHUNK_OVERLAP = 100

def chunk_text(text: str, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if not text:
        return []
    if overlap >= chunk_size or overlap < 0:
        raise ValueError("overlap must be less than chunk_size and non-negative")
    chunks = []
    start = 0
    length = len(text)
    while start < length:
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = end - overlap
    return chunks

def create_chunks(output_path: str = "chunks.json", data_dir: str = None):
    if data_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        data_dir = os.path.join(os.path.dirname(script_dir), "data")
    
    if not os.path.isdir(data_dir):
        raise ValueError(f"Data directory does not exist: {data_dir}")
    
    output_path = os.path.abspath(output_path)
    docs = load_documents_from_dir(data_dir)
    items = []
    for d in docs:
        chunks = chunk_text(d["text"])
        for i, c in enumerate(chunks):
            items.append({
                "id": f"{d['id']}_chunk_{i}",
                "source": d['id'],
                "text": c
            })
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"Created {len(items)} chunks -> {output_path}")
    return items

if __name__ == "__main__":
    create_chunks()
