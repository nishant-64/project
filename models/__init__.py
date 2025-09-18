# models/__init__.py
"""
Model management for the document translation application.
"""

from .model_loader import TranslationModel, load_translation_model

__all__ = [
    'TranslationModel',
    'load_translation_model'
]