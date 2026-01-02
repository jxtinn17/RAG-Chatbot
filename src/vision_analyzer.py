import os
import requests
from PIL import Image
from io import BytesIO

def analyze_image_with_groq_vision(image_path: str, question: str = None) -> str:
    """Analyze image using multiple vision APIs"""
    try:
        img = Image.open(image_path).convert('RGB')
        width, height = img.size
        
        # Resize for API
        if width > 800 or height > 800:
            img.thumbnail((800, 800))
        
        # Convert to bytes
        buffered = BytesIO()
        img.save(buffered, format="JPEG")
        img_bytes = buffered.getvalue()
        
        # Try multiple HF models
        hf_token = os.getenv("HUGGINGFACE_TOKEN")
        models = [
            "Salesforce/blip-image-captioning-base",
            "nlpconnect/vit-gpt2-image-captioning",
            "microsoft/git-base"
        ]
        
        caption = None
        if hf_token:
            for model in models:
                try:
                    print(f"Trying {model}...")
                    response = requests.post(
                        f"https://api-inference.huggingface.co/models/{model}",
                        headers={"Authorization": f"Bearer {hf_token}"},
                        data=img_bytes,
                        timeout=20
                    )
                    
                    print(f"Response: {response.status_code}")
                    if response.status_code == 200:
                        result = response.json()
                        print(f"Result: {result}")
                        
                        if isinstance(result, list) and len(result) > 0:
                            caption = result[0].get('generated_text', '')
                            if caption:
                                print(f"✓ Vision success: {caption}")
                                break
                    elif response.status_code == 503:
                        print(f"Model loading, trying next...")
                        continue
                    else:
                        print(f"Error {response.status_code}: {response.text}")
                except Exception as e:
                    print(f"Model {model} failed: {e}")
                    continue
        
        if caption:
            # Enhance with Groq
            groq_key = os.getenv("GROQ_API_KEY")
            if groq_key and question:
                prompt = f"Image shows: {caption}\n\nQuestion: {question}\n\nAnswer:"
                
                try:
                    r = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                        json={"model": "llama-3.1-8b-instant", "messages": [{"role": "user", "content": prompt}], "max_tokens": 500},
                        timeout=10
                    )
                    if r.status_code == 200:
                        return r.json()["choices"][0]["message"]["content"]
                except:
                    pass
            
            if question:
                return f"I can see: {caption}\n\nAnswer: Based on the image, {caption.lower()}."
            else:
                return f"I can see: {caption}"
        
        return f"Image ({width}x{height}px). Vision models are loading, please try again in a moment."
        
    except Exception as e:
        return f"Error: {str(e)}"
