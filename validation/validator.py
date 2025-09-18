# validation/validator.py
import docx
from config import logger

def validate_formatting_preservation(original_path: str, translated_path: str) -> dict:
    """Validate that formatting was preserved during translation"""
    try:
        original_doc = docx.Document(original_path)
        translated_doc = docx.Document(translated_path)
        
        validation_results = {
            'paragraph_count_match': len(original_doc.paragraphs) == len(translated_doc.paragraphs),
            'table_count_match': len(original_doc.tables) == len(translated_doc.tables),
            'style_preservation': True,
            'issues': []
        }
        
        # Check paragraph styles and formatting
        for i, (orig_para, trans_para) in enumerate(zip(original_doc.paragraphs, translated_doc.paragraphs)):
            if orig_para.style != trans_para.style:
                validation_results['style_preservation'] = False
                validation_results['issues'].append(f"Paragraph {i} style mismatch")
            
            if orig_para.alignment != trans_para.alignment:
                validation_results['style_preservation'] = False
                validation_results['issues'].append(f"Paragraph {i} alignment mismatch")
        
        return validation_results
    except Exception as e:
        return {
            'paragraph_count_match': False,
            'table_count_match': False,
            'style_preservation': False,
            'issues': [f"Validation failed: {e}"]
        }