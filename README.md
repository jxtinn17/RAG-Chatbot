# 🤖 RAG Chatbot

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.68+-green.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A Retrieval-Augmented Generation (RAG) chatbot that allows users to upload documents and ask questions about their content using AI.

## ✨ Features

- 📄 **Document Upload**: Support for PDF, DOCX, TXT files
- 🤖 **AI-Powered Chat**: Groq API integration with fallback responses
- 🔍 **Semantic Search**: ChromaDB vector database for document retrieval
- 🌐 **Modern Web UI**: Responsive chat interface
- ⚡ **Auto-Processing**: Documents indexed automatically on upload

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/rag-chatbot.git
   cd rag-chatbot
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment (Optional)**
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

5. **Run the application**
   ```bash
   uvicorn src.app:app --reload --port 8000
   ```

6. **Open your browser**
   ```
   http://localhost:8000
   ```

## 📖 Usage

1. **Upload Documents**: Click the 📎 button to upload PDF, DOCX, or TXT files
2. **Ask Questions**: Type your questions about the uploaded documents
3. **Get AI Responses**: Receive contextual answers based on your documents

## 🛠️ Development

See [PROJECT_DOCS.md](PROJECT_DOCS.md) for detailed documentation.

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📧 Contact

Your Name - your.email@example.com

Project Link: [https://github.com/yourusername/rag-chatbot](https://github.com/yourusername/rag-chatbot)