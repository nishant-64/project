# document_handlers/__init__.py
"""
Document handling functionality for the document translation application.
"""

from .readers import read_docx_enhanced, read_pdf_enhanced, read_pptx_enhanced
from .formatters import copy_run_format, replace_text_preserve_runs, srgb_to_rgb
from .translators import (
    translate_docx_preserve_exact_formatting,
    translate_docx_xml_level,
    translate_pptx_preserve,
    translate_pdf_preserve
)

__all__ = [
    'read_docx_enhanced',
    'read_pdf_enhanced', 
    'read_pptx_enhanced',
    'copy_run_format',
    'replace_text_preserve_runs',
    'srgb_to_rgb',
    'translate_docx_preserve_exact_formatting',
    'translate_docx_xml_level',
    'translate_pptx_preserve',
    'translate_pdf_preserve'
]