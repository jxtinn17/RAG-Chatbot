"""Quick document processing without subprocess overhead"""
import os
import json
from sentence_transformers import SentenceTransformer
import chromadb

def quick_process_documents():
    """Fast document processing"""
    try:
        # Import functions
        from .load_docs import create_chunks
        
        # Create chunks
        chunks = create_chunks()
        
        if not chunks:
            print("No chunks to process")
            return
        
        # Build vector store
        texts = [c["text"] for c in chunks]
        ids = [c["id"] for c in chunks]
        metadatas = [{"source": c["source"]} for c in chunks]
        
        encoder = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = encoder.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        
        client = chromadb.PersistentClient(path="vector_store")
        try:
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
        
        print(f"Processed {len(chunks)} chunks successfully")
        
    except Exception as e:
        print(f"Quick process error: {e}")

if __name__ == "__main__":
    quick_process_documents()
