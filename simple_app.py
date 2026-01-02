from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os
import shutil
import json
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import chromadb
import requests
from pypdf import PdfReader
from docx import Document

load_dotenv()

app = FastAPI(title="RAG Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

class QRequest(BaseModel):
    question: str

# Global variables
_retriever = None
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 100

def load_document(file_path):
    """Load document content"""
    ext = file_path.lower().split('.')[-1]
    
    if ext == 'txt':
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    elif ext == 'pdf':
        text = []
        reader = PdfReader(file_path)
        for page in reader.pages:
            text.append(page.extract_text() or "")
        return "\n".join(text)
    elif ext in ['docx', 'doc']:
        doc = Document(file_path)
        text = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text.append(paragraph.text)
        return "\n".join(text)
    return ""

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Split text into chunks"""
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = end - overlap
    return chunks

def process_documents():
    """Process all documents and build vector store"""
    try:
        # Load documents
        documents = []
        data_dir = "data"
        
        if not os.path.exists(data_dir):
            return False
            
        for filename in os.listdir(data_dir):
            if filename.lower().endswith(('.txt', '.pdf', '.docx', '.doc')):
                file_path = os.path.join(data_dir, filename)
                content = load_document(file_path)
                if content.strip():
                    chunks = chunk_text(content)
                    for i, chunk in enumerate(chunks):
                        documents.append({
                            'id': f"{filename}_chunk_{i}",
                            'text': chunk,
                            'source': filename
                        })
        
        if not documents:
            return False
        
        # Build vector store
        texts = [doc['text'] for doc in documents]
        ids = [doc['id'] for doc in documents]
        metadatas = [{'source': doc['source']} for doc in documents]
        
        encoder = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = encoder.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        
        client = chromadb.PersistentClient(path="vector_store")
        try:
            collection = client.get_collection(name="documents")
            client.delete_collection(name="documents")
        except:
            pass
        
        collection = client.create_collection(name="documents")
        collection.add(
            documents=texts,
            embeddings=embeddings.tolist(),
            ids=ids,
            metadatas=metadatas
        )
        
        global _retriever
        _retriever = None  # Reset retriever
        return True
    except Exception as e:
        print(f"Processing error: {e}")
        return False

def query_documents(question):
    """Query the vector store"""
    global _retriever
    try:
        if _retriever is None:
            client = chromadb.PersistentClient(path="vector_store")
            collection = client.get_collection(name="documents")
            encoder = SentenceTransformer("all-MiniLM-L6-v2")
            _retriever = {'client': client, 'collection': collection, 'encoder': encoder}
        
        query_embedding = _retriever['encoder'].encode([question])
        results = _retriever['collection'].query(
            query_embeddings=query_embedding.tolist(),
            n_results=3,
            include=["documents", "metadatas"]
        )
        
        if results['documents'] and results['documents'][0]:
            docs = []
            for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
                docs.append({'text': doc, 'meta': meta})
            return docs
        return []
    except Exception as e:
        print(f"Query error: {e}")
        return []

def generate_answer(question, docs):
    """Generate answer using Groq or simple response"""
    if not docs:
        return "I couldn't find relevant information in your documents."
    
    # Try Groq API
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        try:
            context = "\n\n".join([doc['text'] for doc in docs])
            prompt = f"""Based on the following documents, answer the question:

Documents:
{context}

Question: {question}

Answer:"""
            
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.5,
                    "max_tokens": 500
                },
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"Groq API error: {e}")
    
    # Simple fallback
    context = docs[0]['text'][:300] + "..."
    return f"Based on your documents:\n\n{context}"

@app.post("/chat")
async def chat(request: QRequest):
    """Handle chat requests"""
    try:
        question = request.question.strip()
        if not question:
            return {"answer": "Please provide a question.", "sources": []}
        
        docs = query_documents(question)
        answer = generate_answer(question, docs)
        sources = list(set([doc['meta']['source'] for doc in docs if 'meta' in doc and 'source' in doc['meta']]))
        
        return {"answer": answer, "sources": sources}
    except Exception as e:
        return {"answer": f"Error: {str(e)}", "sources": []}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload and process files"""
    try:
        os.makedirs("data", exist_ok=True)
        file_path = os.path.join("data", file.filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Auto-process
        success = process_documents()
        
        return {
            "message": f"File {file.filename} uploaded and processed!" if success else f"File {file.filename} uploaded.",
            "processed": success
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/files")
async def list_files():
    """List files"""
    try:
        if not os.path.exists("data"):
            return {"files": []}
        
        files = []
        for fname in os.listdir("data"):
            fpath = os.path.join("data", fname)
            if os.path.isfile(fpath):
                files.append({"name": fname, "size": os.path.getsize(fpath)})
        return {"files": files}
    except Exception as e:
        return {"files": [], "error": str(e)}

@app.delete("/files")
async def delete_files():
    """Delete all files"""
    try:
        deleted = []
        if os.path.exists("data"):
            for fname in os.listdir("data"):
                fpath = os.path.join("data", fname)
                if os.path.isfile(fpath):
                    os.remove(fpath)
                    deleted.append(fname)
        
        if os.path.exists("vector_store"):
            shutil.rmtree("vector_store")
        
        global _retriever
        _retriever = None
        
        return {"message": f"Deleted {len(deleted)} files", "deleted": deleted}
    except Exception as e:
        return {"message": f"Error: {str(e)}"}

@app.post("/process")
async def process_docs():
    """Process documents"""
    success = process_documents()
    return {"success": success, "message": "Documents processed!" if success else "Processing failed"}