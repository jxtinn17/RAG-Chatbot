# src/chat_engine.py
import os
import html
from sentence_transformers import SentenceTransformer
# import chromadb
from typing import List
from dotenv import load_dotenv

load_dotenv()

CHROMA_DIR = "vector_store"
COLLECTION_NAME = "documents"
EMBED_MODEL = "all-MiniLM-L6-v2"
TOP_K = 4

# ------- Retrieval -------
class Retriever:
    def __init__(self, persist_directory=CHROMA_DIR, model_name=EMBED_MODEL):
        try:
            self.client = chromadb.PersistentClient(path=persist_directory)
            self.collection = self.client.get_collection(name=COLLECTION_NAME)
        except (FileNotFoundError, ValueError, KeyError) as err:
            raise RuntimeError("Vector store not found. Run build_vectorstore.py first.") from err
        self.embedder = SentenceTransformer(model_name)

    def embed(self, texts: List[str]):
        return self.embedder.encode(texts, convert_to_numpy=True)

    def retrieve(self, query: str, k=TOP_K):
        if not query or not isinstance(query, str):
            return []
        try:
            q_emb = self.embed([query])
            result = self.collection.query(query_embeddings=q_emb.tolist(), n_results=k, include=["documents", "metadatas"])
            if not isinstance(result, dict) or 'documents' not in result or 'metadatas' not in result or 'ids' not in result:
                return []
        except Exception:
            return []
        docs = []
        if result.get('documents') and len(result['documents']) > 0 and len(result['documents'][0]) > 0:
            docs_list = result['documents'][0]
            metas_list = result['metadatas'][0]
            ids_list = result['ids'][0]
            if len(docs_list) == len(metas_list) == len(ids_list):
                for doc, meta, doc_id in zip(docs_list, metas_list, ids_list):
                    docs.append({"id": doc_id, "text": doc, "meta": meta})
        return docs

# ------- LLM wrappers -------
def generate_with_groq(prompt: str) -> str:
    try:
        import requests
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not found")
        
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": "You are a helpful AI assistant that answers questions based on provided documents. CRITICAL: ALWAYS respond in the SAME LANGUAGE as the user's question and document content. Be accurate, concise, and helpful."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.5,
                "max_tokens": 800
            },
            timeout=30
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as err:
        raise RuntimeError(f"Groq API failed: {err}") from err

def simple_response_generator(query: str, docs: list) -> str:
    if not docs:
        return "I couldn't find relevant information in your documents. Please make sure you have documents loaded in the data/ folder."
    
    query_lower = query.lower()
    query_words = [word for word in query_lower.split() if len(word) > 2]
    
    relevant_sentences = []
    sources = set()
    
    for doc in docs[:4]:
        text = doc['text']
        source = doc.get('meta', {}).get('source', 'unknown')
        if source != 'unknown':
            sources.add(source)
        
        sentences = [s.strip() for s in text.replace('\n', ' ').split('.') if len(s.strip()) > 20]
        
        for sentence in sentences[:5]:
            sentence_lower = sentence.lower()
            score = sum(1 for word in query_words if word in sentence_lower)
            if score > 0:
                relevant_sentences.append((sentence, score))
    
    relevant_sentences.sort(key=lambda x: x[1], reverse=True)
    
    if relevant_sentences:
        top_sentences = [s[0] for s in relevant_sentences[:3]]
        response = "Based on your documents:\n\n" + "\n\n".join(top_sentences)
        if sources:
            response += f"\n\nSources: {', '.join(sorted(sources))}"
    else:
        response = "Based on your documents:\n\n"
        for doc in docs[:2]:
            text = doc['text'][:250].replace('\n', ' ').strip()
            if text:
                response += text + "...\n\n"
        if sources:
            response += f"Sources: {', '.join(sorted(sources))}"
    
    return response

def choose_generator(prompt: str, query: str = "", docs: list = None) -> str:
    if os.getenv("GROQ_API_KEY"):
        try:
            return generate_with_groq(prompt)
        except Exception as e:
            print(f"Groq failed: {e}")
    
    return simple_response_generator(query, docs or [])

def make_prompt(query: str, retrieved_docs: list) -> str:
    context = "\n\n".join([f"{d['text']}" for d in retrieved_docs])
    return f"""You are a helpful AI assistant. Use the following information from documents to answer the question accurately and concisely.

IMPORTANT: Answer in the SAME LANGUAGE as the question and document content.

Document Information:
{context}

Question: {query}

Provide a clear, direct answer based on the information above. If the answer isn't in the documents, say so.

Answer:"""

_retriever = None

def answer_query(query: str):
    global _retriever
    try:
        if not query or not isinstance(query, str) or len(query.strip()) == 0:
            return {"answer": "Please provide a valid question.", "sources": []}
        
        if _retriever is None:
            _retriever = Retriever()
        
        docs = _retriever.retrieve(query.strip())
        
        if not docs:
            return {"answer": "I couldn't find relevant information in your documents.", "sources": []}
        
        prompt = make_prompt(query.strip(), docs)
        resp = choose_generator(prompt, query.strip(), docs)
        
        sources = list(set([d.get("meta", {}).get("source", "unknown") for d in docs if d.get("meta", {}).get("source")]))
        
        return {"answer": resp, "sources": sources}
        
    except Exception as e:
        print(f"Error: {e}")
        return {"answer": "I'm having trouble processing your question. Make sure the vector store is built.", "sources": []}

if __name__ == "__main__":
    q = input("Question: ")
    out = answer_query(q)
    print("Answer:\n", out["answer"])
    print("Sources:", out["sources"])
