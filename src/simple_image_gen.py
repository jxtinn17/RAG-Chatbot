import base64
import os
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()

def create_simple_image(prompt: str) -> str:
    """Generate real AI images using Hugging Face Inference API"""
    
    api_token = os.getenv("HUGGINGFACE_TOKEN")
    if not api_token:
        return "Error: HUGGINGFACE_TOKEN not found in .env file"
    
    try:
        client = InferenceClient(token=api_token)
        image = client.text_to_image(
            prompt, 
            model="black-forest-labs/FLUX.1-schnell"
        )
        
        from io import BytesIO
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        return f"data:image/png;base64,{img_base64}"
            
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Full error: {error_details}")
        return f"Error: {str(e) if str(e) else 'Unknown error occurred'}"