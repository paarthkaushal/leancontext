import re
from pathlib import Path # easy way to handle file paths and extensions
from charset_normalizer import from_path #easy way to detect file encodings
import fitz  # PyMuPDF for PDF extraction
import docx # python-docx for DOCX extraction

# --- THE FRONT DOOR ---

def unstructured(file):
    """Master Engine: Extracts and sanitizes unstructured text."""
    raw_text = unstructured_open(file)
    return clean_text(raw_text)

# --- PHASE 1: SANITIZATION ---

def clean_text(text: str) -> str:
    """Strips formatting artifacts to save LLM tokens."""
    if not text:
        return ""
    # Kill Word ghosts (non-breaking spaces and zero-width characters)
    text = text.replace('\xa0', ' ').replace('\u200b', '')
    # Collapse horizontal space (turns massive tab gaps into a single space)
    text = re.sub(r'[ \t]+', ' ', text)
    # Collapse vertical space (turns 3+ blank lines into exactly 2)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'\n\d+\n', '\n', text)        # strip standalone page numbers

    return text.strip()

# --- PHASE 2: EXTRACTION ---

def unstructured_open(file):
    path = Path(file)
    if not path.is_file():
        raise FileNotFoundError(f"File does not exist: {file}")    
    if path.stat().st_size == 0:
        raise ValueError(f"File is empty: {file}") 
     
    ext = path.suffix.lower()

    if ext in ['.txt', '.md']:
        return text_opener(file)
    elif ext == '.pdf':
        return pdf_opener(file)
    elif ext == '.docx':
        return docx_opener(file)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    
def text_opener(file):
    try:
        with open(file, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        result = from_path(file).best()
        encoding = result.encoding if result is not None else "utf-8"
        with open(file, 'r', encoding=encoding) as f:
            return f.read()
        
def pdf_opener(file):
    try:
        with fitz.open(file) as doc:
            text_blocks = [page.get_text() for page in doc]
        return "\n\n".join(text_blocks)        
    except Exception as e:
        # Catch both password-protected and corrupted PDFs safely
        raise ValueError(f"Failed to read PDF. File may be encrypted or broken: {e}")            

def docx_opener(file):
    try:
        doc = docx.Document(file)
        # Extract paragraph text, stripping out entirely blank lines
        paragraphs = [para.text.strip() for para in doc.paragraphs if para.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as e:
        raise ValueError(f"Failed to read DOCX. File may be corrupted: {e}")