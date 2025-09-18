# document_handlers/translators.py
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from io import BytesIO
import docx
from pptx import Presentation
import fitz
from config import logger
from translation.translator import translate_with_rules
from document_handlers.formatters import replace_text_preserve_runs, srgb_to_rgb

def translate_docx_preserve_exact_formatting(input_path: str, target_lang: str, max_retries: int = 2) -> str:
    """
    Translate DOCX while preserving EXACT formatting
    """
    try:
        doc = docx.Document(input_path)
        
        # Process all paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                # Store paragraph-level formatting
                original_style = paragraph.style
                original_alignment = paragraph.alignment
                
                # Replace text while preserving run formatting
                replace_text_preserve_runs(paragraph, target_lang, max_retries)
                
                # Restore paragraph-level formatting
                try:
                    paragraph.style = original_style
                    paragraph.alignment = original_alignment
                except Exception as e:
                    logger.debug(f"Could not restore paragraph formatting: {e}")
        
        # Process tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if paragraph.text.strip():
                            original_style = paragraph.style
                            original_alignment = paragraph.alignment
                            
                            replace_text_preserve_runs(paragraph, target_lang, max_retries)
                            
                            try:
                                paragraph.style = original_style
                                paragraph.alignment = original_alignment
                            except Exception as e:
                                logger.debug(f"Could not restore cell paragraph formatting: {e}")
        
        # Process headers and footers
        for section in doc.sections:
            # Headers
            try:
                for paragraph in section.header.paragraphs:
                    if paragraph.text.strip():
                        original_style = paragraph.style
                        original_alignment = paragraph.alignment
                        
                        replace_text_preserve_runs(paragraph, target_lang, max_retries)
                        
                        try:
                            paragraph.style = original_style
                            paragraph.alignment = original_alignment
                        except:
                            pass
            except Exception as e:
                logger.debug(f"Could not process header: {e}")
            
            # Footers
            try:
                for paragraph in section.footer.paragraphs:
                    if paragraph.text.strip():
                        original_style = paragraph.style
                        original_alignment = paragraph.alignment
                        
                        replace_text_preserve_runs(paragraph, target_lang, max_retries)
                        
                        try:
                            paragraph.style = original_style
                            paragraph.alignment = original_alignment
                        except:
                            pass
            except Exception as e:
                logger.debug(f"Could not process footer: {e}")
        
        # Save to temporary file
        output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        doc.save(output_path.name)
        output_path.close()
        return output_path.name
        
    except Exception as e:
        logger.error(f"DOCX formatting preservation failed: {e}")
        # Fallback to XML method
        return translate_docx_xml_level(input_path, target_lang, max_retries)

def translate_docx_xml_level(input_path: str, target_lang: str, max_retries: int = 2) -> str:
    """
    XML-Level DOCX translation for perfect formatting preservation
    """
    try:
        # Read DOCX as ZIP and extract document.xml
        with zipfile.ZipFile(input_path, 'r') as docx_zip:
            document_xml = docx_zip.read('word/document.xml')
            
            # Parse XML
            root = ET.fromstring(document_xml)
            
            # Define namespaces
            namespaces = {
                'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
            }
            
            # Find and translate all text elements while preserving XML structure
            for t_elem in root.findall('.//w:t', namespaces):
                if t_elem.text and t_elem.text.strip():
                    original_text = t_elem.text
                    translated_text = translate_with_rules(original_text, target_lang, max_retries)
                    t_elem.text = translated_text
            
            # Create new DOCX with translated content
            output_buffer = BytesIO()
            with zipfile.ZipFile(output_buffer, 'w', zipfile.ZIP_DEFLATED) as new_zip:
                # Copy all files except document.xml
                for item in docx_zip.infolist():
                    if item.filename != 'word/document.xml':
                        new_zip.writestr(item, docx_zip.read(item.filename))
                
                # Write modified document.xml
                new_document_xml = ET.tostring(root, encoding='utf-8', xml_declaration=True)
                new_zip.writestr('word/document.xml', new_document_xml)
            
            # Save to temporary file
            output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
            output_buffer.seek(0)
            output_path.write(output_buffer.getvalue())
            output_path.close()
            
            return output_path.name
            
    except Exception as e:
        logger.error(f"XML-level translation failed: {e}")
        return None

def translate_pptx_preserve(input_path: str, target_lang: str, max_retries: int = 2) -> str:
    """Enhanced PPTX translation with formatting preservation"""
    prs = Presentation(input_path)

    def xlate(s: str) -> str:
        return translate_with_rules(s, target_lang, max_retries) if s and s.strip() else s

    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text_frame") and shape.text_frame:
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        if run.text and run.text.strip():
                            run.text = xlate(run.text)

    out_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pptx")
    prs.save(out_tmp.name)
    return out_tmp.name

def translate_pdf_preserve(input_path: str, target_lang: str, max_retries: int = 2) -> str:
    """Translate a PDF while hiding the source text and keeping only the translation visible."""

    # Open the PDF
    doc = fitz.open(input_path)

    span_list = []

    # First pass: extract spans + translations
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        for b in blocks:
            if "lines" not in b:
                continue
            for l in b["lines"]:
                for s in l["spans"]:
                    original = s["text"].strip()
                    if not original:
                        continue
                    bbox = fitz.Rect(s["bbox"])
                    translated = translate_with_rules(original, target_lang, max_retries)
                    span_list.append({
                        "page": page,
                        "bbox": bbox,
                        "text": original,
                        "translated": translated,
                        "font": s["font"],
                        "size": s["size"],
                        "color": s["color"],
                        "flags": s["flags"]
                    })

    # Build a new PDF where only translations are visible
    new_doc = fitz.open()

    # Group spans by page number
    spans_by_page = {}
    for span in span_list:
        pgno = span["page"].number
        spans_by_page.setdefault(pgno, []).append(span)

    # Process each page
    for pno in range(len(doc)):
        orig_page = doc[pno]
        rect = orig_page.rect

        # Render original page to image as background
        try:
            pix = orig_page.get_pixmap()  # you can pass matrix=fitz.Matrix(2,2) for higher resolution
            try:
                img_bytes = pix.tobytes("png")
            except TypeError:
                img_bytes = pix.getPNGData()  # fallback for older PyMuPDF
        except Exception as e:
            logger.error(f"Failed to render page {pno} to image: {e}")
            new_page = new_doc.new_page(width=rect.width, height=rect.height)
            img_bytes = None
        else:
            new_page = new_doc.new_page(width=rect.width, height=rect.height)
            if img_bytes:
                try:
                    new_page.insert_image(rect, stream=img_bytes)
                except Exception as e:
                    logger.warning(f"Could not insert background image on page {pno}: {e}")

        # get spans for this page
        spans_on_page = spans_by_page.get(pno, [])

        # Cover original text bboxes with white rectangles
        for span in spans_on_page:
            try:
                new_page.draw_rect(span["bbox"], color=(1, 1, 1), fill=(1, 1, 1))
            except Exception as e:
                logger.debug(f"draw_rect failed for page {pno} bbox {span['bbox']}: {e}")

        # Insert translated text into the same bboxes
        for span in spans_on_page:
            bbox = span["bbox"]
            translated = span.get("translated", "")
            color = srgb_to_rgb(span["color"])
            flags = span["flags"]
            size = span["size"]

            if target_lang == "zh":
                original_font = span["font"].lower()
                if "serif" in original_font or "times" in original_font or "song" in original_font:
                    fontname = "china-s"
                else:
                    fontname = "china-ss"
            else:
                fontname = "helv"
                if flags & 16 == 16:
                    fontname = "hebo"
                if flags & 2 == 2:
                    fontname = "hein"
                if flags & 18 == 18:
                    fontname = "hebi"

            current_size = size
            while True:
                try:
                    rc = new_page.insert_textbox(
                        bbox,
                        translated,
                        fontname=fontname,
                        fontsize=current_size,
                        color=color,
                        align=0,
                    )
                except Exception as e:
                    logger.debug(f"insert_textbox error on page {pno} bbox {bbox}: {e}")
                    rc = -1

                if rc >= 0:
                    break
                current_size -= 0.5
                if current_size < 3:
                    logger.warning("Could not fit text, too small")
                    break

    # Save new translated PDF
    output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf").name
    new_doc.save(output_path)
    new_doc.close()
    doc.close()
    return output_path