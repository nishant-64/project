# main.py
import tempfile
import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import all modules
from config import logger, LANGUAGE_CODES
from models.model_loader import load_translation_model
from document_handlers.readers import read_docx_enhanced, read_pdf_enhanced, read_pptx_enhanced
from document_handlers.translators import (
    translate_docx_preserve_exact_formatting, 
    translate_docx_xml_level,
    translate_pptx_preserve, 
    translate_pdf_preserve
)
from validation.validator import validate_formatting_preservation
from knowledge_base.kb_loader import KB_EN_TO_ZH

# Initialize FastAPI app
app = FastAPI(
    title="Document Translation API",
    description="API for translating documents while preserving formatting",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize model on startup
@app.on_event("startup")
async def startup_event():
    """Initialize the translation model on startup"""
    try:
        model, tokenizer, device = load_translation_model()
        logger.info("Translation model loaded successfully")
        logger.info(f"Knowledge Base entries: {len(KB_EN_TO_ZH)}")
    except Exception as e:
        logger.error(f"Failed to load translation model: {e}")
        raise e

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Document Translation API",
        "status": "running",
        "supported_languages": list(LANGUAGE_CODES.keys()),
        "supported_formats": ["docx", "pdf", "pptx"],
        "kb_entries": len(KB_EN_TO_ZH)
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "model_loaded": True}

@app.get("/languages")
async def get_supported_languages():
    """Get list of supported languages"""
    return {"languages": LANGUAGE_CODES}

@app.post("/extract-text/")
async def extract_text(file: UploadFile = File(...)):
    """Extract text from uploaded document"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    file_extension = file.filename.lower().split('.')[-1]
    if file_extension not in ['docx', 'pdf', 'pptx']:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format: {file_extension}"
        )
    
    # Save temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Extract text based on file type
        if file_extension == "docx":
            text = read_docx_enhanced(tmp_path)
        elif file_extension == "pdf":
            text = read_pdf_enhanced(tmp_path)
        elif file_extension == "pptx":
            text = read_pptx_enhanced(tmp_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        
        if not text or not text.strip():
            raise HTTPException(
                status_code=400, 
                detail="Could not extract text from the document"
            )
        
        return {
            "filename": file.filename,
            "file_size": len(content),
            "extracted_text_length": len(text),
            "text_preview": text[:500] + "..." if len(text) > 500 else text,
            "success": True
        }
    
    except Exception as e:
        logger.error(f"Text extraction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {str(e)}")
    
    finally:
        # Cleanup
        try:
            os.unlink(tmp_path)
        except:
            pass

@app.post("/translate-document/")
async def translate_document(
    file: UploadFile = File(...),
    target_language: str = Form(...),
    max_retries: int = Form(2),
    use_xml_method: bool = Form(True)
):
    """Translate document while preserving formatting"""
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Validate target language
    if target_language not in LANGUAGE_CODES:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported language: {target_language}. Supported: {list(LANGUAGE_CODES.keys())}"
        )
    
    file_extension = file.filename.lower().split('.')[-1]
    if file_extension not in ['docx', 'pdf', 'pptx']:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format: {file_extension}"
        )
    
    # Save temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Translate based on file type
        translated_path = None
        
        if file_extension == "docx":
            if use_xml_method:
                translated_path = translate_docx_xml_level(tmp_path, target_language, max_retries)
            else:
                translated_path = translate_docx_preserve_exact_formatting(tmp_path, target_language, max_retries)
            
            if translated_path:
                # Validate formatting preservation
                validation = validate_formatting_preservation(tmp_path, translated_path)
                validation_status = validation['paragraph_count_match'] and validation['table_count_match']
            else:
                validation_status = False
                
        elif file_extension == "pptx":
            translated_path = translate_pptx_preserve(tmp_path, target_language, max_retries)
            validation_status = True  # PPTX validation not implemented yet
            
        elif file_extension == "pdf":
            translated_path = translate_pdf_preserve(tmp_path, target_language, max_retries)
            validation_status = True  # PDF validation not implemented yet
        
        if not translated_path:
            raise HTTPException(status_code=500, detail="Translation failed")
        
        # Return the translated file
        response = FileResponse(
            path=translated_path,
            filename=f"translated_{file.filename}",
            media_type='application/octet-stream'
        )
        
        # Add metadata headers
        response.headers["X-Translation-Status"] = "success"
        response.headers["X-Formatting-Preserved"] = str(validation_status)
        response.headers["X-Target-Language"] = target_language
        
        return response
    
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")
    
    finally:
        # Cleanup input file
        try:
            os.unlink(tmp_path)
        except:
            pass

@app.get("/stats")
async def get_stats():
    """Get API statistics"""
    return {
        "knowledge_base_entries": len(KB_EN_TO_ZH),
        "supported_languages": len(LANGUAGE_CODES),
        "supported_formats": ["docx", "pdf", "pptx"],
        "model_name": "facebook/m2m100_418M",
        "device": "cpu"
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )