# document_handlers/readers.py
import docx
import fitz  # PyMuPDF for PDF
from pptx import Presentation
from config import logger

def read_docx_enhanced(file_path):
    """Enhanced DOCX reader that preserves structure"""
    try:
        doc = docx.Document(file_path)
        content = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                content.append(paragraph.text.strip())
        
        for table in doc.tables:
            for row in table.rows:
                row_data = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_data.append(cell.text.strip())
                if row_data:
                    content.append(" | ".join(row_data))
        
        return "\n\n".join(content)
    except Exception as e:
        logger.error(f"Error reading DOCX: {str(e)}")
        return ""

def read_pdf_enhanced(file_path):
    """Enhanced PDF reader with better text extraction"""
    try:
        doc = fitz.open(file_path)
        content = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    block_text = ""
                    for line in block["lines"]:
                        for span in line["spans"]:
                            block_text += span["text"] + " "
                    
                    block_text = block_text.strip()
                    if block_text and len(block_text) > 10:
                        content.append(block_text)
        
        doc.close()
        return "\n\n".join(content)
    except Exception as e:
        logger.error(f"Error reading PDF: {str(e)}")
        return ""

def read_pptx_enhanced(file_path):
    """Enhanced PPTX reader"""
    try:
        prs = Presentation(file_path)
        content = []
        
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_content = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_content.append(shape.text.strip())
            
            if slide_content:
                content.append(f"Slide {slide_num}:\n" + "\n".join(slide_content))
        
        return "\n\n".join(content)
    except Exception as e:
        logger.error(f"Error reading PPTX: {str(e)}")
        return ""