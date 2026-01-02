# src/app.py
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import shutil
import asyncio
from dotenv import load_dotenv
from .chat_engine import answer_query
from fastapi.staticfiles import StaticFiles
from PIL import Image
import requests
import base64
from io import BytesIO
import json
from docx import Document
from .analytics import Analytics
from .summarizer import DocumentSummarizer
from .exporter import ConversationExporter
import PyPDF2
from pptx import Presentation
import pandas as pd
from transformers import pipeline
import json
from sentence_transformers import SentenceTransformer
import chromadb
from .load_docs import create_chunks

load_dotenv()

app = FastAPI(title="RAG Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QRequest(BaseModel):
    question: str

async def analyze_image_with_ai(image_path: str) -> str:
    """Quick image analysis using Groq AI"""
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Image uploaded. You can ask questions about it."
        
        # Get image info
        img = Image.open(image_path)
        width, height = img.size
        
        # Use Groq to generate description based on filename and context
        filename = os.path.basename(image_path)
        prompt = f"Based on the filename '{filename}', provide a brief, generic description of what this image likely contains. Keep it under 50 words."
        
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 100
            },
            timeout=5
        )
        
        if response.status_code == 200:
            description = response.json()["choices"][0]["message"]["content"]
            return f"Image ({width}x{height}): {description}"
        else:
            return f"Image uploaded ({width}x{height} pixels). You can ask questions about it."
            
    except Exception as e:
        print(f"Quick analysis error: {e}")
        return "Image uploaded. You can ask questions about it."

def quick_process_docs():
    """Quick inline document processing"""
    try:
        # Create chunks
        chunks = create_chunks()
        if not chunks:
            return
        
        # Build vector store
        texts = [c["text"] for c in chunks]
        ids = [c["id"] for c in chunks]
        metadatas = [{"source": c["source"]} for c in chunks]
        
        encoder = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = encoder.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        
        client = chromadb.PersistentClient(path="vector_store")
        try:
            collection = client.get_collection(name="documents")
            # Only delete if rebuilding completely
            client.delete_collection(name="documents")
            collection = client.create_collection(name="documents")
        except:
            collection = client.create_collection(name="documents")
        
        collection.add(
            documents=texts,
            embeddings=embeddings.tolist(),
            ids=ids,
            metadatas=metadatas
        )
        print(f"Processed {len(chunks)} chunks")
    except Exception as e:
        print(f"Processing error: {e}")

async def process_documents_background():
    """Process documents in background"""
    try:
        await asyncio.to_thread(quick_process_docs)
    except Exception as e:
        print(f"Doc processing error: {e}")

@app.get("/files")
async def list_files():
    """List all uploaded files"""
    try:
        data_dir = "data"
        if not os.path.exists(data_dir):
            return {"files": []}
        
        files = []
        for fname in os.listdir(data_dir):
            fpath = os.path.join(data_dir, fname)
            if os.path.isfile(fpath) and not fname.endswith('.txt'):
                files.append({
                    "name": fname,
                    "size": os.path.getsize(fpath),
                    "type": "image" if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')) else "document"
                })
        return {"files": files}
    except Exception as e:
        return {"files": [], "error": str(e)}

@app.delete("/files")
async def delete_all_files():
    """Delete all uploaded files"""
    try:
        data_dir = "data"
        if not os.path.exists(data_dir):
            return {"message": "No files to delete"}
        
        deleted = []
        for fname in os.listdir(data_dir):
            fpath = os.path.join(data_dir, fname)
            if os.path.isfile(fpath):
                os.remove(fpath)
                deleted.append(fname)
        
        return {"message": f"Deleted {len(deleted)} files", "deleted": deleted}
    except Exception as e:
        return {"message": f"Error deleting files: {str(e)}"}

# Load vision model once at startup
_vision_pipe = None

def load_vision_model():
    global _vision_pipe
    if _vision_pipe is None:
        print("Loading BLIP vision model...")
        _vision_pipe = pipeline("image-to-text", model="Salesforce/blip-image-captioning-base", max_new_tokens=50)
        print("Vision model loaded!")

async def analyze_document_detailed(file_path: str, user_question: str = None) -> str:
    """Comprehensive document/image analysis with detailed extraction"""
    try:
        filename = os.path.basename(file_path)
        file_ext = filename.lower().split('.')[-1]
        document_content = ""
        
        # Handle images - see and analyze them
        if file_ext in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
            try:
                from .vision_analyzer import analyze_image_with_groq_vision
                
                print(f"Analyzing image: {filename}")
                document_content = analyze_image_with_groq_vision(file_path, user_question)
                print(f"✓ Analysis complete")
                
                # Return directly if we have a question
                if user_question:
                    return document_content
                    
            except Exception as ex:
                print(f"Image error: {ex}")
                document_content = f"Error: {str(ex)}"
            basic_caption = "an image"
        elif file_ext == 'txt':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                document_content = f.read()[:3000]
            basic_caption = "a text document"
        elif file_ext == 'url':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                for line in content.split('\n'):
                    if line.startswith('URL='):
                        url = line.replace('URL=', '').strip()
                        document_content = f"This is a URL shortcut to: {url}\n\nBased on the URL, this appears to be related to: {filename.replace('.url', '')}"
                        break
            basic_caption = "a URL shortcut file"
        elif file_ext == 'pdf':
            try:
                with open(file_path, 'rb') as f:
                    pdf = PyPDF2.PdfReader(f)
                    for page in pdf.pages[:5]:
                        document_content += page.extract_text() + "\n"
                    document_content = document_content[:3000]
                basic_caption = "a PDF document"
            except:
                basic_caption = "a PDF document"
        elif file_ext == 'docx':
            try:
                doc = Document(file_path)
                for para in doc.paragraphs[:50]:
                    document_content += para.text + "\n"
                document_content = document_content[:3000]
                basic_caption = "a Word document"
            except:
                basic_caption = "a Word document"
        elif file_ext == 'pptx':
            try:
                prs = Presentation(file_path)
                slide_count = 0
                for slide in prs.slides:
                    slide_count += 1
                    document_content += f"\n--- Slide {slide_count} ---\n"
                    for shape in slide.shapes:
                        if hasattr(shape, "text") and shape.text.strip():
                            document_content += shape.text.strip() + "\n"
                    if slide_count >= 10:
                        break
                document_content = document_content[:3000]
                basic_caption = f"a PowerPoint presentation with {slide_count} slides"
            except Exception as ex:
                print(f"PPTX extraction error: {ex}")
                basic_caption = "a PowerPoint presentation"
        elif file_ext in ['xlsx', 'xls', 'csv']:
            try:
                if file_ext == 'csv':
                    df = pd.read_csv(file_path, nrows=100)
                    basic_caption = "a CSV file"
                else:
                    df = pd.read_excel(file_path, nrows=100)
                    basic_caption = "an Excel spreadsheet"
                
                document_content = f"{basic_caption.capitalize()} with {len(df)} rows and {len(df.columns)} columns\n\nColumns: {', '.join(df.columns.tolist())}\n\nData:\n"
                document_content += df.to_string(max_rows=50, max_cols=10)[:1800]
            except Exception as ex:
                print(f"File extraction error: {ex}")
                if file_ext in ['xlsx', 'xls']:
                    import traceback
                    traceback.print_exc()
                    return f"Error reading Excel file: {str(ex)}. Make sure pandas and openpyxl are installed: pip install pandas openpyxl"
                else:
                    return f"Error reading CSV file: {str(ex)}"
        else:
            basic_caption = f"a {file_ext} document"
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return f"File uploaded: {filename}. Please add GROQ_API_KEY to analyze."
        
        # Create comprehensive analysis prompt
        if user_question:
            # Limit content to avoid token limits
            if document_content and len(document_content.strip()) > 10:
                content_preview = document_content[:2000]
                print(f"Using extracted content: {content_preview[:100]}...")
                prompt = f"""Content from {filename}:
{content_preview}

Question: {user_question}

Answer based on the content above."""  
            else:
                print(f"No content extracted from {filename}")
                return f"I couldn't extract any content from {filename}. The image may be empty or the text extraction failed. Please try a different image or provide more details about what you want to know."
        else:
            if file_ext == 'url':
                prompt = f"""URL Shortcut Analysis:
File: {filename}
{document_content}

Provide analysis:
1. What is this URL about?
2. What type of content/service does it link to?
3. Purpose of this link

Be concise and informative."""
            else:
                prompt = f"""Document Analysis:
File: {filename}
Type: {file_ext}
{f'Content: {document_content}' if document_content else f'Description: {basic_caption}'}

Provide a comprehensive analysis including:
1. Document Type (certificate, invoice, report, presentation, etc.)
2. Key Information:
   - Company/Organization name
   - Person name (if present)
   - Dates (issue date, expiry date, validity period)
   - Certificate domain/field (if certificate)
   - Important numbers (ID, certificate number, amounts, etc.)
   - Main topics/content summary
   - Any other critical details

Extract ALL visible information in a clear, structured format."""
                
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 500,
                "temperature": 0.3
            },
            timeout=15
        )
        
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"].strip()
        else:
            # Fallback if API fails
            if user_question and document_content:
                return f"Based on the document, here's what I found:\n\n{document_content[:500]}\n\n(Note: Full AI analysis unavailable - API error {response.status_code})"
            return f"Could not analyze document. API error: {response.status_code}"
            
    except Exception as e:
        print(f"Analysis error: {e}")
        # Return helpful fallback
        if document_content and user_question:
            return f"I found this content in the document:\n\n{document_content[:600]}\n\nPlease review this content to answer your question: {user_question}"
        return "Error analyzing file. Please try uploading again."

# Store last uploaded file info globally
_last_file = {"path": None, "type": None}

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    try:
        data_dir = "data"
        os.makedirs(data_dir, exist_ok=True)
        file_path = os.path.join(data_dir, file.filename)
        
        # Save file
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        # Store file info (treat all as documents for detailed analysis)
        _last_file["path"] = file_path
        _last_file["type"] = "document"
        
        return {"message": f"✅ File uploaded: {file.filename}\n\nAsk me anything about it!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def generate_image(prompt: str) -> str:
    """Generate image using simple PIL"""
    print(f"Generating image for: {prompt}")
    
    try:
        from .simple_image_gen import create_simple_image
        result = create_simple_image(prompt)
        
        if result.startswith("data:image"):
            print("Image generated successfully!")
            return result
        else:
            return result
    except Exception as e:
        print(f"Image generation error: {e}")
        return f"Image generation failed: {str(e)}"

def answer_general_question(question: str) -> str:
    """Answer general questions using Groq AI"""
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "I need an API key to answer general questions. Please add your GROQ_API_KEY to the .env file."
        
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": "You are a helpful AI assistant. ALWAYS respond in the SAME LANGUAGE as the user's question. Provide accurate, informative answers. Be conversational and helpful."},
                    {"role": "user", "content": question}
                ],
                "temperature": 0.7,
                "max_tokens": 1000
            },
            timeout=30
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"I'm having trouble processing your question right now. Error: {str(e)}"

@app.post("/chat")
async def chat(req: QRequest):
    if not req.question or len(req.question.strip()) == 0:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    try:
        question = req.question.strip()
        question_lower = question.lower()
        
        # Check for image generation requests (must have generate/create keywords)
        is_image_request = False
        gen_keywords = ["generate", "create", "draw", "make"]
        if any(kw in question_lower for kw in gen_keywords):
            if "image" in question_lower or "picture" in question_lower or "photo" in question_lower:
                is_image_request = True
        
        if is_image_request:
            # Extract the subject
            prompt = question
            
            # Remove common prefixes
            for phrase in ["generate image of", "create image of", "generate an image of", "create an image of",
                          "draw me", "make image of", "make an image of", "show me image of", 
                          "give me image of", "picture of", "photo of", "image of",
                          "generate", "create", "draw", "make", "show me", "give me"]:
                if question_lower.startswith(phrase):
                    prompt = question[len(phrase):].strip()
                    break
                elif phrase in question_lower:
                    start_idx = question_lower.find(phrase) + len(phrase)
                    prompt = question[start_idx:].strip()
                    break
            
            # Clean up prompt
            prompt = prompt.replace("image", "").replace("picture", "").replace("photo", "").strip()
            
            if not prompt or len(prompt) < 2:
                prompt = "a beautiful scene"
            
            print(f"Image generation request: {prompt}")
            
            # Run image generation
            try:
                image_result = await asyncio.wait_for(
                    asyncio.to_thread(generate_image, prompt),
                    timeout=90.0
                )
                
                if image_result.startswith("data:image"):
                    return {"answer": f"Generated image: {prompt}", "sources": [], "image": image_result}
                else:
                    return {"answer": f"Image generation error: {image_result}", "sources": []}
            except asyncio.TimeoutError:
                return {"answer": "Image generation timed out. Please try again!", "sources": []}
            except Exception as e:
                print(f"Image generation error: {e}")
                return {"answer": f"Image generation failed: {str(e)}", "sources": []}
        
        # Route based on uploaded file type
        if _last_file["path"] and os.path.exists(_last_file["path"]):
            # Use comprehensive analyzer for ALL file types
            print(f"Analyzing file: {_last_file['path']}")
            answer = await asyncio.wait_for(
                analyze_document_detailed(_last_file["path"], question),
                timeout=30.0
            )
            
            # Delete file after answering
            try:
                os.remove(_last_file["path"])
                print(f"Deleted file: {_last_file['path']}")
                _last_file["path"] = None
                _last_file["type"] = None
            except Exception as e:
                print(f"Failed to delete file: {e}")
            
            return {"answer": answer, "sources": ["AI Document Analysis"]}
        
        # No files uploaded - answer general questions
        try:
            answer = await asyncio.wait_for(
                asyncio.to_thread(answer_general_question, question),
                timeout=30.0
            )
            return {"answer": answer, "sources": []}
        except asyncio.TimeoutError:
            return {"answer": "Request timed out. Please try again.", "sources": []}
        except Exception as e:
            return {"answer": f"Error: {str(e)}", "sources": []}
            
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return {"answer": "I'm experiencing technical difficulties. Please try again.", "sources": []}

# Initialize analytics
analytics_data_path = os.path.join(os.path.dirname(__file__), "..", "analytics_data.json")
analytics = Analytics(analytics_data_path)

@app.get("/analytics")
async def get_analytics():
    """Get analytics data"""
    try:
        return analytics.get_dashboard_data()
    except Exception as e:
        return {"error": str(e)}

@app.post("/summarize")
async def summarize_document(req: dict):
    """Summarize a document"""
    try:
        file_path = req.get("file_path")
        summary_type = req.get("summary_type", "brief")
        
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")
        
        # Read file content
        if file_path.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        elif file_path.endswith('.pdf'):
            try:
                with open(file_path, 'rb') as f:
                    pdf = PyPDF2.PdfReader(f)
                    content = ""
                    for page in pdf.pages[:5]:
                        content += page.extract_text() + "\n"
            except:
                content = "Could not extract PDF content"
        else:
            content = "Unsupported file type for summarization"
        
        summarizer = DocumentSummarizer()
        result = summarizer.summarize(content, summary_type)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/export")
async def export_conversation(req: dict):
    """Export conversation to various formats"""
    try:
        format_type = req.get("format", "markdown")
        messages = req.get("messages", [])
        
        if not messages:
            raise HTTPException(status_code=400, detail="No messages provided")
        
        if format_type == "markdown":
            content = ConversationExporter.to_markdown(messages)
        elif format_type == "text":
            content = ConversationExporter.to_text(messages)
        elif format_type == "html":
            content = ConversationExporter.to_html(messages)
        else:
            raise HTTPException(status_code=400, detail="Unsupported format")
        
        return {"content": content, "format": format_type}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# serve simple frontend
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")