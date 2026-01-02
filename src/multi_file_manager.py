"""Multi-file management and comparison"""
import os
from typing import List, Dict
import requests

class MultiFileManager:
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        self.active_files: Dict[str, str] = {}  # filename: content
    
    def add_file(self, filename: str, content: str):
        """Add file to active session"""
        self.active_files[filename] = content[:2000]  # Limit content
    
    def remove_file(self, filename: str):
        """Remove file from session"""
        if filename in self.active_files:
            del self.active_files[filename]
    
    def get_active_files(self) -> List[str]:
        """Get list of active files"""
        return list(self.active_files.keys())
    
    def compare_files(self, file1: str, file2: str) -> Dict:
        """Compare two files"""
        if file1 not in self.active_files or file2 not in self.active_files:
            return {"error": "One or both files not found"}
        
        prompt = f"""Compare these two documents and provide:
1. Main similarities
2. Key differences
3. Unique points in each document

Document 1 ({file1}):
{self.active_files[file1]}

Document 2 ({file2}):
{self.active_files[file2]}

Comparison:"""
        
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 800,
                    "temperature": 0.3
                },
                timeout=25
            )
            
            if response.status_code == 200:
                return {
                    "comparison": response.json()["choices"][0]["message"]["content"].strip(),
                    "files": [file1, file2]
                }
            else:
                return {"error": f"API error: {response.status_code}"}
        
        except Exception as e:
            return {"error": str(e)}
    
    def search_across_files(self, query: str) -> Dict:
        """Search for information across all active files"""
        if not self.active_files:
            return {"error": "No active files"}
        
        files_content = "\n\n".join([
            f"=== {filename} ===\n{content}"
            for filename, content in self.active_files.items()
        ])
        
        prompt = f"""Search across these documents for: "{query}"

Documents:
{files_content}

Provide:
1. Which document(s) contain relevant information
2. The relevant information found
3. Summary of findings

Answer:"""
        
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 600,
                    "temperature": 0.3
                },
                timeout=25
            )
            
            if response.status_code == 200:
                return {
                    "results": response.json()["choices"][0]["message"]["content"].strip(),
                    "files_searched": len(self.active_files)
                }
            else:
                return {"error": f"API error: {response.status_code}"}
        
        except Exception as e:
            return {"error": str(e)}
    
    def clear_all(self):
        """Clear all active files"""
        self.active_files.clear()
