# utils/text_utils.py
import re
import nltk
from config import logger, TIME_PATTERNS

def setup_nltk():
    """Attempt to ensure punkt is installed; fallback is safe regex."""
    try:
        nltk.data.find('tokenizers/punkt')
        return True
    except LookupError:
        try:
            nltk.download('punkt', quiet=True)
            nltk.data.find('tokenizers/punkt')
            return True
        except Exception as e:
            logger.warning("NLTK punkt download failed: %s", e)
            return False

nltk_available = setup_nltk()

def safe_sent_tokenize(text):
    """Prefer NLTK punkt for English; for minutes prefer newline + punctuation aware splitting."""
    if not text or not text.strip():
        return []
    # If the text looks like minutes (many newlines), split on double newlines first
    if text.count("\n\n") > 3:
        parts = []
        for para in text.split("\n\n"):
            para = para.strip()
            if not para:
                continue
            # Keep short paragraphs as-is; otherwise use sentence tokenizer
            if len(para) < 200:
                parts.append(para)
            else:
                if nltk_available:
                    from nltk.tokenize import sent_tokenize
                    parts.extend(sent_tokenize(para))
                else:
                    parts.extend(re.split(r'(?<=[\.\?\!])\s+', para))
        return [p.strip() for p in parts if p.strip()]
    # fallback to sentence split
    if nltk_available:
        from nltk.tokenize import sent_tokenize
        try:
            return sent_tokenize(text)
        except Exception:
            return re.split(r'(?<=[\.\?\!])\s+', text)
    return re.split(r'(?<=[\.\?\!])\s+', text)

def clean_text(text):
    """Clean but keep punctuation and CJK characters"""
    if not text:
        return text
    # normalize whitespace
    text = re.sub(r'\u00A0', ' ', text)  # non-breaking spaces
    text = re.sub(r'\s+', ' ', text).strip()
    # remove control characters except standard punctuation
    text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '', text)
    return text

def preserve_formatting_elements(text):
    """Identify and preserve URLs, emails, and citations"""
    preserved_elements = {}
    
    # Find URLs
    url_pattern = r'https?://[^\s]+'
    urls = re.findall(url_pattern, text)
    for i, url in enumerate(urls):
        placeholder = f"__URL_{i}__"
        text = text.replace(url, placeholder)
        preserved_elements[placeholder] = url
    
    # Find email addresses
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)
    for i, email in enumerate(emails):
        placeholder = f"__EMAIL_{i}__"
        text = text.replace(email, placeholder)
        preserved_elements[placeholder] = email
    
    # Find citations like [1] [2] [3]
    citation_pattern = r'\[[0-9]+\]'
    citations = re.findall(citation_pattern, text)
    for i, citation in enumerate(citations):
        placeholder = f"__CITATION_{i}__"
        text = text.replace(citation, placeholder)
        preserved_elements[placeholder] = citation
    
    return text, preserved_elements

def preserve_time_tokens(text):
    preserved = {}
    tmp = text
    idx = 0
    for pat, placeholder_fmt in TIME_PATTERNS:
        for m in re.finditer(pat, tmp):
            ph = placeholder_fmt % idx
            preserved[ph] = m.group(1)
            tmp = tmp.replace(m.group(1), ph, 1)
            idx += 1
    return tmp, preserved

def restore_time_tokens(text, preserved):
    for ph, orig in preserved.items():
        text = text.replace(ph, orig)
    return text

def restore_formatting_elements(text, preserved_elements):
    """Restore preserved formatting elements after translation"""
    for placeholder, original in preserved_elements.items():
        text = text.replace(placeholder, original)
    return text

def intelligent_chunk_text(text, max_len=400):
    """Intelligent text chunking that preserves sentence boundaries"""
    if len(text) <= max_len:
        return [text]
    
    sentences = safe_sent_tokenize(text)
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        if len(current_chunk + sentence) > max_len:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence + " "
        else:
            current_chunk += sentence + " "
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks