#!/usr/bin/env python3
"""
Setup script for RAG Chatbot
Run this after installing requirements to set up your chatbot
"""

import os
import sys
from pathlib import Path

def main():
    print("🤖 RAG Chatbot Setup")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists("src/app.py"):
        print("❌ Please run this script from the chatbot_project directory")
        return
    
    # Check if data directory exists and has files
    data_dir = Path("data")
    if not data_dir.exists():
        data_dir.mkdir()
        print("📁 Created data/ directory")
    
    data_files = list(data_dir.glob("*.txt")) + list(data_dir.glob("*.pdf"))
    if not data_files:
        print("📄 Please add some .txt or .pdf files to the data/ directory")
        print("   Example: copy your documents to data/")
        return
    
    print(f"📚 Found {len(data_files)} document(s) in data/")
    
    # Load and build vector store
    print("\n🔄 Processing documents...")
    try:
        os.system("python src/load_docs.py")
        os.system("python src/build_vectorstore.py")
        print("✅ Vector store built successfully!")
    except Exception as e:
        print(f"❌ Error building vector store: {e}")
        return
    
    # Check for API keys
    print("\n🔑 Checking LLM configuration...")
    if os.getenv("OPENAI_API_KEY"):
        print("✅ OpenAI API key found")
    else:
        print("⚠️  No OpenAI API key found")
        print("   Set OPENAI_API_KEY environment variable or install Ollama")
        print("   The chatbot will use document-based responses as fallback")
    
    print("\n🚀 Setup complete!")
    print("\nTo start the chatbot:")
    print("   uvicorn src.app:app --reload --port 8000")
    print("\nThen open: http://localhost:8000")

if __name__ == "__main__":
    main()