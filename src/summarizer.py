"""Document summarization module"""
import os
import requests
from typing import Dict

class DocumentSummarizer:
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
    
    def summarize(self, content: str, summary_type: str = "brief") -> Dict[str, str]:
        """
        Summarize document content
        summary_type: 'brief', 'detailed', 'bullet_points', 'key_facts'
        """
        if not self.api_key:
            return {"error": "GROQ_API_KEY not found"}
        
        prompts = {
            "brief": "Provide a brief 2-3 sentence summary of this document:",
            "detailed": "Provide a comprehensive summary covering all main points:",
            "bullet_points": "Summarize this document in bullet points (5-10 key points):",
            "key_facts": "Extract the key facts, dates, numbers, and important information:",
            "executive": "Create an executive summary suitable for business presentation:"
        }
        
        prompt = f"""{prompts.get(summary_type, prompts['brief'])}

{content[:3000]}

Summary:"""
        
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 500,
                    "temperature": 0.3
                },
                timeout=20
            )
            
            if response.status_code == 200:
                summary = response.json()["choices"][0]["message"]["content"].strip()
                return {
                    "summary": summary,
                    "type": summary_type,
                    "word_count": len(summary.split())
                }
            else:
                return {"error": f"API error: {response.status_code}"}
        
        except Exception as e:
            return {"error": str(e)}
    
    def extract_key_points(self, content: str) -> Dict:
        """Extract key points from document"""
        prompt = f"""Analyze this document and extract:
1. Main Topic
2. Key Points (5-7 points)
3. Important Dates
4. Important Numbers/Statistics
5. Action Items (if any)

Document:
{content[:3000]}

Format as JSON."""
        
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 600,
                    "temperature": 0.2
                },
                timeout=20
            )
            
            if response.status_code == 200:
                return {"analysis": response.json()["choices"][0]["message"]["content"].strip()}
            else:
                return {"error": f"API error: {response.status_code}"}
        
        except Exception as e:
            return {"error": str(e)}
