# src/build_vectorstore.py
import json
from sentence_transformers import SentenceTransformer
import chromadb

CHROMA_DIR = "vector_store"
COLLECTION_NAME = "documents"

def build_vectorstore(chunks_path="chunks.json", persist_directory=CHROMA_DIR, model_name="all-MiniLM-L6-v2"):
    # load chunks
    try:
        with open(chunks_path, "r", encoding="utf-8") as f:
            chunks = json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Chunks file not found: {chunks_path}. Run load_docs.py first.")
    
    if not chunks:
        raise ValueError("No chunks found in the file.")

    texts = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [{"source": c["source"]} for c in chunks]

    # encode using sentence-transformers
    encoder = SentenceTransformer(model_name)
    embeddings = encoder.encode(texts, show_progress_bar=True, convert_to_numpy=True)

    # create chroma client & collection
    client = chromadb.PersistentClient(path=persist_directory)
    # Get or create collection (don't delete existing)
    try:
        collection = client.get_collection(name=COLLECTION_NAME)
        # Clear only if we're rebuilding
        client.delete_collection(name=COLLECTION_NAME)
        collection = client.create_collection(name=COLLECTION_NAME)
    except Exception:
        collection = client.create_collection(name=COLLECTION_NAME)

    # add into collection
    collection.add(
        documents=texts,
        embeddings=embeddings.tolist(),
        ids=ids,
        metadatas=metadatas
    )
    print(f"Persisted Chroma vector store to {persist_directory}")

if __name__ == "__main__":
    build_vectorstore()
