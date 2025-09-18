# Project Structure and File Organization

## Directory Structure
```
project/
├── main.py                          # Main FastAPI application
├── streamlit_app.py                 # Streamlit interface
├── config.py                        # Configuration and constants
├── requirements.txt                 # Python dependencies
├── utils/
│   ├── __init__.py
│   ├── system_utils.py              # System and CPU utilities
│   └── text_utils.py                # Text processing utilities
├── knowledge_base/
│   ├── __init__.py
│   └── kb_loader.py                 # Knowledge base loading and lookup
├── models/
│   ├── __init__.py
│   └── model_loader.py              # Translation model management
├── translation/
│   ├── __init__.py
│   ├── quality_validator.py         # Translation quality validation
│   └── translator.py               # Core translation functionality
├── document_handlers/
│   ├── __init__.py
│   ├── readers.py                   # Document text extraction
│   ├── formatters.py                # Document formatting utilities
│   └── translators.py              # Document translation with formatting
└── validation/
    ├── __init__.py
    └── validator.py                 # Document validation utilities
```

## File Descriptions

### Core Files
- **main.py**: FastAPI application with REST API endpoints for document translation
- **streamlit_app.py**: Streamlit web interface for document translation
- **config.py**: Configuration constants, logging setup, and global settings

### Utils Package
- **system_utils.py**: CPU management and system utilities
- **text_utils.py**: Text processing, tokenization, and formatting preservation

### Knowledge Base Package
- **kb_loader.py**: Knowledge base loading and fuzzy lookup functionality

### Models Package
- **model_loader.py**: Translation model loading and management (M2M100)

### Translation Package
- **quality_validator.py**: Translation quality validation logic
- **translator.py**: Core translation functionality with enhanced features

### Document Handlers Package
- **readers.py**: Document text extraction for DOCX, PDF, PPTX
- **formatters.py**: Document formatting preservation utilities
- **translators.py**: Document translation while preserving formatting

### Validation Package
- **validator.py**: Document formatting validation after translation

## Running the Application

### FastAPI Server
```bash
python main.py
```
Server will run on http://localhost:8000

### Streamlit Interface
```bash
streamlit run streamlit_app.py
```
Interface will be available on http://localhost:8501

## API Endpoints

### FastAPI Endpoints
- `GET /`: Root endpoint with API information
- `GET /health`: Health check
- `GET /languages`: Supported languages
- `POST /extract-text/`: Extract text from document
- `POST /translate-document/`: Translate document with formatting preservation
- `GET /stats`: API statistics

## Key Features
- Document translation with exact formatting preservation
- Support for DOCX, PDF, PPTX formats
- Knowledge base integration for improved translations
- CPU-optimized processing
- Quality validation
- Both API and web interface options