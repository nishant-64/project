# translation/translator.py
import torch
import re
from config import logger
from models.model_loader import load_translation_model
from utils.system_utils import get_language_code
from utils.text_utils import clean_text, preserve_formatting_elements, preserve_time_tokens, restore_formatting_elements, restore_time_tokens
from knowledge_base.kb_loader import kb_lookup_fuzzy
from translation.quality_validator import is_translation_valid

def translate_text_enhanced(text, target_lang, max_retries=2):
    """Enhanced translation with CPU optimization and FIXED quality checks"""
    if not text or not text.strip():
        return text
    
    try:
        model, tokenizer, device = load_translation_model()
        
        cleaned_text = clean_text(text)
        processed_text, preserved_elements = preserve_formatting_elements(cleaned_text)
        processed_text, preserved_time = preserve_time_tokens(processed_text)
        
        for attempt in range(max_retries):
            try:
                # Set source language for M2M100
                tokenizer.src_lang = "en"
                
                # Encode with proper parameters - ensure tensors are on CPU
                encoded = tokenizer(
                    processed_text,
                    return_tensors="pt",
                    truncation=True,
                    padding=True,
                    max_length=512
                )
                
                # Generate translation with improved parameters
                with torch.no_grad():
                    # Get target language token ID
                    target_lang_code = get_language_code(target_lang)
                    forced_bos_token_id = tokenizer.lang_code_to_id.get(target_lang_code, None)
                    
                    if forced_bos_token_id is None:
                        # Fallback to direct generation
                        generated_tokens = model.generate(
                            **encoded,
                            max_length=1024,
                            num_beams=3,  # Reduced from 4 to 3 for speed
                            length_penalty=0.8,  # Increased from 0.6
                            early_stopping=True,
                            do_sample=False,
                            no_repeat_ngram_size=2  # Prevent repetition
                        )
                    else:
                        generated_tokens = model.generate(
                            **encoded,
                            forced_bos_token_id=forced_bos_token_id,
                            max_length=1024,
                            num_beams=3,  # Reduced from 4 to 3
                            length_penalty=0.8,  # Increased from 0.6
                            early_stopping=True,
                            do_sample=False,
                            no_repeat_ngram_size=2  # Prevent repetition
                        )
                
                translated = tokenizer.decode(generated_tokens[0], skip_special_tokens=True)
                
                # FIXED: More lenient quality check
                if is_translation_valid(translated, processed_text):
                    final_translation = restore_formatting_elements(translated, preserved_elements)
                    final_translation = restore_time_tokens(final_translation, preserved_time)
                    logger.debug(f"Translation successful on attempt {attempt + 1}")
                    return final_translation
                else:
                    logger.warning(f"Poor quality translation detected, retrying... (attempt {attempt + 1})")
                    # If this is the last attempt, return what we have rather than failing
                    if attempt == max_retries - 1:
                        logger.info("Using best available translation despite quality issues")
                        final_translation = restore_formatting_elements(translated, preserved_elements)
                        final_translation = restore_time_tokens(final_translation, preserved_time)
                        return final_translation
            
            except Exception as e:
                logger.error(f"Translation error on attempt {attempt + 1}: {str(e)}")
                if attempt == max_retries - 1:
                    logger.warning(f"All translation attempts failed, returning original text")
                    restored_text = restore_formatting_elements(processed_text, preserved_elements)
                    restored_text = restore_time_tokens(restored_text, preserved_time)
                    return restored_text
        
        return text
        
    except Exception as e:
        logger.error(f"Critical translation error: {str(e)}")
        return text  # Return original instead of stopping the app

def translate_run_text(original_text, target_lang, max_retries=2):
    """
    Translate a small piece of text using KB first, then model fallback.
    Keeps very short items (dates/names) intact when no good translation found.
    """
    if not original_text or not original_text.strip():
        return original_text

    # Try KB fuzzy lookup
    kb_hit = kb_lookup_fuzzy(original_text)
    if kb_hit:
        return kb_hit

    # Preserve time tokens and urls/emails
    preserved = {}
    tmp, preserved_time = preserve_time_tokens(original_text)
    tmp, preserved_format = preserve_formatting_elements(tmp)
    preserved.update(preserved_time)
    preserved.update(preserved_format)

    # Call translate_text_enhanced (existing) on tmp
    translated = translate_text_enhanced(tmp, target_lang, max_retries)
    # restore preserved tokens
    translated = restore_formatting_elements(translated, preserved_format)
    translated = restore_time_tokens(translated, preserved_time)
    return translated

def translate_with_rules(text: str, target_lang: str, max_retries: int = 2) -> str:
    """Apply user-specified rules for translation target handling."""
    if not text or not text.strip():
        return text

    cleaned_text = clean_text(text)
    processed_text, preserved_elements = preserve_formatting_elements(cleaned_text)
    processed_text, preserved_time = preserve_time_tokens(processed_text)

    tl = target_lang.lower().strip()

    if tl == "en":
        restored = restore_formatting_elements(processed_text, preserved_elements)
        restored = restore_time_tokens(restored, preserved_time)
        return restored

    if tl == "zh":
        key = re.sub(r"\s+", " ", processed_text.strip().lower())
        kb_hit = kb_lookup_fuzzy(key)
        if kb_hit:
            restored = restore_formatting_elements(kb_hit, preserved_elements)
            restored = restore_time_tokens(restored, preserved_time)
            return restored
        return translate_text_enhanced(text, target_lang=tl, max_retries=max_retries)

    return translate_text_enhanced(text, target_lang=tl, max_retries=max_retries)

def translate_pointwise(text: str, target_lang: str, max_retries: int = 2) -> str:
    """Translate text line by line (point-wise), preserving structure."""
    lines = text.splitlines()
    translated_lines = []

    for line in lines:
        if line.strip():
            translated_line = translate_with_rules(line, target_lang, max_retries)
            translated_lines.append(translated_line)
        else:
            translated_lines.append("")

    return "\n".join(translated_lines)