# document_handlers/formatters.py
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from io import BytesIO
import docx
from pptx import Presentation
import fitz
from config import logger
from translation.translator import translate_with_rules, translate_run_text

def copy_run_format(source_run, target_run):
    """Copy all formatting from source run to target run"""
    try:
        # Font properties
        if source_run.font.name:
            target_run.font.name = source_run.font.name
        if source_run.font.size:
            target_run.font.size = source_run.font.size
        
        # Style properties
        if source_run.bold is not None:
            target_run.bold = source_run.bold
        if source_run.italic is not None:
            target_run.italic = source_run.italic
        if source_run.underline is not None:
            target_run.underline = source_run.underline
        
        # Color properties
        try:
            if source_run.font.color.rgb:
                target_run.font.color.rgb = source_run.font.color.rgb
        except:
            pass
        
        try:
            if source_run.font.highlight_color:
                target_run.font.highlight_color = source_run.font.highlight_color
        except:
            pass
            
    except Exception as e:
        logger.debug(f"Could not copy some formatting: {e}")

def replace_text_preserve_runs(paragraph, target_lang, max_retries=2):
    """
    Iterate runs and translate each run independently to keep inline formatting.
    If translating each run produces awkward results, you can detect and fallback to whole-paragraph translation.
    """
    if not paragraph.text.strip():
        return

    # Heuristic: if paragraph has many tiny runs (<3 chars) we will coalesce them into larger groups
    runs = paragraph.runs
    if not runs:
        return

    # If single run, preserve its formatting and translate full
    if len(runs) == 1:
        run = runs[0]
        translated = translate_run_text(run.text, target_lang, max_retries)
        run.text = translated
        return

    # Otherwise, translate run-by-run but coalesce very short runs
    new_texts = []
    run_groups = []
    buffer = ""
    buffer_runs = []
    for run in runs:
        text = run.text or ""
        if len(text.strip()) == 0:
            # keep as empty run
            if buffer:
                run_groups.append((buffer, buffer_runs))
                buffer = ""
                buffer_runs = []
            run_groups.append((text, [run]))
            continue
        if len(text) < 6:  # small chunk; buffer it
            buffer += text
            buffer_runs.append(run)
        else:
            if buffer:
                buffer += text
                buffer_runs.append(run)
                run_groups.append((buffer, buffer_runs))
                buffer = ""
                buffer_runs = []
            else:
                run_groups.append((text, [run]))
    if buffer:
        run_groups.append((buffer, buffer_runs))

    # Translate each group and replace text into the first run of that group, clearing others
    for group_text, group_runs in run_groups:
        translated = translate_run_text(group_text, target_lang, max_retries)
        # apply to first run, clear the others
        first_run = group_runs[0]
        first_run.text = translated
        # clear others
        for rr in group_runs[1:]:
            rr.text = ""

def srgb_to_rgb(srgb):
    r = ((srgb >> 16) & 0xFF) / 255.0
    g = ((srgb >> 8) & 0xFF) / 255.0
    b = (srgb & 0xFF) / 255.0
    return (r, g, b)