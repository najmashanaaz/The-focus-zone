import fitz  # PyMuPDF
import docx
import os

def read_pdf(file_path):
    """
    Extracts text from a PDF file using PyMuPDF.
    """
    text = []
    try:
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            page_text = page.get_text()
            if page_text.strip():
                text.append(f"--- Page {page_num + 1} ---\n{page_text}")
        doc.close()
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
        raise e
    
    return "\n\n".join(text)

def read_docx(file_path):
    """
    Extracts text from a DOCX file using python-docx.
    """
    try:
        doc = docx.Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
        return "\n".join(full_text)
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
        raise e

def read_txt(file_path):
    """
    Extracts text from a TXT file.
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading TXT {file_path}: {e}")
        raise e

def extract_text_from_file(file_path):
    """
    Orchestrates extraction based on file extension.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return read_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        return read_docx(file_path)
    elif ext in ['.txt', '.md']:
        return read_txt(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")
