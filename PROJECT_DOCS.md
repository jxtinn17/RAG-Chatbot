# RAG Chatbot Project Documentation

## Overview
A Retrieval-Augmented Generation (RAG) chatbot built with FastAPI that allows users to upload documents and ask questions about their content using AI.

## Features
- 📄 **Document Upload**: Support for PDF, DOCX, TXT files
- 🤖 **AI Chat**: Powered by Groq API with fallback responses
- 🔍 **Vector Search**: ChromaDB for semantic document retrieval
- 🌐 **Web Interface**: Modern responsive frontend
- ⚡ **Auto-Processing**: Documents processed automatically on upload

## Project Structure
```
chatbot_project/
├── src/
│   ├── app.py              # Main FastAPI application
│   ├── chat_engine.py      # Chat and retrieval logic
│   ├── load_docs.py        # Document loading utilities
│   ├── build_vectorstore.py # Vector store creation
│   └── utils.py            # Helper functions
├── frontend/
│   └── index.html          # Web interface
├── data/                   # Document upload folder
├── vector_store/           # ChromaDB storage
├── requirements.txt        # Python dependencies
└── README.md              # Setup instructions
```

## Installation & Setup

### 1. Environment Setup
```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration
Create `.env` file:
```env
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Run Application
```bash
# Method 1: Direct command
uvicorn src.app:app --reload --port 8000

# Method 2: Using batch file
run_server.bat
```

### 4. Access Application
Open http://localhost:8000 in your browser

## Usage

### Document Upload
1. Click the 📎 button in the chat interface
2. Select PDF, DOCX, or TXT files
3. Files are automatically processed and indexed

### Asking Questions
1. Type your question in the chat input
2. Press Enter or click Send
3. AI responds based on uploaded documents

### File Management
- View uploaded files in the file list
- Delete all files using the clear function

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve web interface |
| POST | `/chat` | Send chat message |
| POST | `/upload` | Upload document |
| GET | `/files` | List uploaded files |
| DELETE | `/files` | Delete all files |
| POST | `/process` | Process documents manually |

## Technical Details

### Document Processing
1. **Loading**: Extract text from PDF/DOCX/TXT files
2. **Chunking**: Split into 2000-character chunks with 100-character overlap
3. **Embedding**: Generate vectors using SentenceTransformers
4. **Storage**: Store in ChromaDB vector database

### Chat Engine
1. **Retrieval**: Find relevant document chunks using semantic search
2. **Generation**: Use Groq API or fallback to simple responses
3. **Context**: Combine retrieved chunks with user question

### Dependencies
- **FastAPI**: Web framework
- **ChromaDB**: Vector database
- **SentenceTransformers**: Text embeddings
- **Groq API**: Language model
- **PyPDF/python-docx**: Document parsing

## Troubleshooting

### Common Issues
- **Vector store not found**: Run document processing first
- **No response**: Check GROQ_API_KEY in .env file
- **Upload fails**: Ensure data/ folder exists
- **Port in use**: Change port in uvicorn command

### Performance Tips
- Use smaller documents for faster processing
- Limit concurrent uploads
- Clear vector store periodically

## Development

### Adding New File Types
1. Update `utils.py` with new loader function
2. Add file extension to allowed types
3. Test with sample files

### Customizing Responses
- Modify prompts in `chat_engine.py`
- Adjust chunk size/overlap in `load_docs.py`
- Change retrieval parameters

## License
This project is for educational purposes (B.Tech Project).

## Support
For issues or questions, check the troubleshooting section or review the code documentation.