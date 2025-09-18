# utils/system_utils.py
import torch
from config import logger

def clear_cpu_cache():
    """Clear CPU cache to free memory"""
    pass  # No GPU cache to clear

def get_cpu_memory_info():
    """Get current CPU memory usage"""
    return 0, 0  # Placeholder values

def check_cpu_memory():
    """Check if sufficient CPU memory is available"""
    return True  # Always return True for CPU

def get_language_code(lang_name):
    """Map language names to M2M100 language codes"""
    from config import LANGUAGE_CODES
    return LANGUAGE_CODES.get(lang_name, lang_name)