# validation/__init__.py
"""
Validation functionality for the document translation application.
"""

from .validator import validate_formatting_preservation

__all__ = [
    'validate_formatting_preservation'
]