# translation/quality_validator.py
import re
from config import logger

def is_translation_valid(translated_text, original_text):
    """
    FIXED: More lenient quality validation to prevent endless retries
    """
    if not translated_text or not translated_text.strip():
        logger.debug("Translation invalid: empty result")
        return False
    
    # Basic length check - be more lenient
    if len(translated_text.strip()) < 2:
        logger.debug("Translation invalid: too short")
        return False
    
    # Check for obvious repetition issues only
    words = translated_text.split()
    if len(words) > 5:  # Only check if we have enough words
        word_counts = {}
        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1
        
        if words:  # Make sure we have words
            max_count = max(word_counts.values())
            # Only flag if more than 60% repetition (was 30%, too strict)
            if max_count > len(words) * 0.6:
                logger.debug(f"Translation invalid: excessive repetition ({max_count}/{len(words)})")
                return False
    
    # Check for major error patterns only
    error_patterns = [
        r'(.)\\1{20,}',  # Same character repeated 20+ times (was 10+)
        r'(\\w+\\s+)\\1{10,}',  # Same word/phrase repeated 10+ times (was 5+)
    ]
    
    for pattern in error_patterns:
        if re.search(pattern, translated_text):
            logger.debug(f"Translation invalid: error pattern detected")
            return False
    
    # If we get here, translation is acceptable
    logger.debug(f"Translation valid: '{translated_text[:50]}...'")
    return True