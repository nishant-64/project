# knowledge_base/__init__.py
"""
Knowledge base management for the document translation application.
"""

from .kb_loader import load_combined_kb, kb_lookup_fuzzy, KB_EN_TO_ZH

__all__ = [
    'load_combined_kb',
    'kb_lookup_fuzzy', 
    'KB_EN_TO_ZH'
]