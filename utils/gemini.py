import os
import google.generativeai as genai
from database.db import get_setting

def get_api_key():
    """
    Get API key from Settings table in database, falling back to environment variable.
    """
    db_key = get_setting('api_key')
    if db_key and db_key.strip():
        return db_key.strip()
    return os.environ.get("GEMINI_API_KEY", "")

def init_gemini():
    """
    Initialize gemini using the retrieved key.
    """
    api_key = get_api_key()
    if not api_key:
        raise ValueError("Gemini API key is not configured. Please set it in the Settings page.")
    genai.configure(api_key=api_key)
    return True

def generate_text(prompt, system_instruction=None, json_mode=False):
    """
    Generates text content using gemini-1.5-flash.
    If json_mode is True, requests JSON output structure.
    """
    init_gemini()
    
    # Configure generation options
    generation_config = {}
    if json_mode:
        generation_config["response_mime_type"] = "application/json"
        
    model_kwargs = {"model_name": "gemini-2.5-flash"}
    if system_instruction:
        model_kwargs["system_instruction"] = system_instruction
        
    if generation_config:
        model_kwargs["generation_config"] = generation_config
        
    model = genai.GenerativeModel(**model_kwargs)
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Gemini generation error: {e}")
        # Re-raise with a user-friendly message
        if "API_KEY_INVALID" in str(e) or "API key not valid" in str(e):
            raise Exception("Invalid Gemini API Key. Please update it in Settings.")
        raise e

def generate_multimodal(image_bytes, prompt, mime_type="image/jpeg"):
    """
    Generates text content from image bytes (gemini-1.5-flash multimodal).
    """
    init_gemini()
    
    model = genai.GenerativeModel("gemini-1.5-flash")
    
    # Convert image bytes to format expected by Gemini SDK
    image_part = {
        "mime_type": mime_type,
        "data": image_bytes
    }
    
    try:
        response = model.generate_content([image_part, prompt])
        return response.text
    except Exception as e:
        print(f"Gemini multimodal generation error: {e}")
        if "API_KEY_INVALID" in str(e) or "API key not valid" in str(e):
            raise Exception("Invalid Gemini API Key. Please update it in Settings.")
        raise e
