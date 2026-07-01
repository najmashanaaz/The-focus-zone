import os
from PIL import Image
import pytesseract
from utils.gemini import generate_multimodal, get_api_key

# We allow checking the settings for custom tesseract path if needed,
# or falling back to the standard program files.
TESSERACT_STANDARD_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'
]

# Set default pytesseract command path if a standard one is found
for path in TESSERACT_STANDARD_PATHS:
    if os.path.exists(path):
        pytesseract.pytesseract.tesseract_cmd = path
        break

def extract_text_from_image(file_path):
    """
    Extracts text from an image. 
    First tries local pytesseract OCR. If Tesseract is not available or fails,
    it falls back to Gemini Multimodal Vision API to do AI-powered OCR.
    """
    # 1. Try local pytesseract OCR
    tess_available = False
    
    # Check if tesseract binary is set up
    cmd = pytesseract.pytesseract.tesseract_cmd
    if cmd and os.path.exists(cmd):
        tess_available = True
    else:
        # Quick check if it is on the PATH
        try:
            pytesseract.get_tesseract_version()
            tess_available = True
        except Exception:
            pass
            
    if tess_available:
        try:
            print("Using local Tesseract OCR...")
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)
            if text.strip():
                return text
        except Exception as e:
            print(f"Local Tesseract OCR failed: {e}. Falling back to Gemini...")
            
    # 2. Hybrid Fallback: Gemini Multimodal API
    print("Using Gemini Multimodal OCR...")
    ext = os.path.splitext(file_path)[1].lower()
    mime_type = "image/jpeg"
    if ext == ".png":
        mime_type = "image/png"
    elif ext in [".jpg", ".jpeg"]:
        mime_type = "image/jpeg"
    elif ext == ".webp":
        mime_type = "image/webp"
        
    try:
        with open(file_path, "rb") as f:
            image_bytes = f.read()
            
        prompt = (
            "We need to transcribe all readable text from this document image. "
            "Perform OCR and return ONLY the extracted text. Maintain the formatting, paragraphs, "
            "and list structures. Do NOT write any conversational banter before or after - return ONLY the transcribed text."
        )
        
        extracted_text = generate_multimodal(image_bytes, prompt, mime_type)
        return extracted_text.strip()
    except Exception as e:
        print(f"Gemini Multimodal OCR failed: {e}")
        raise Exception(f"Failed to extract text from image. Ensure Gemini API key is set in Settings. Details: {e}")
