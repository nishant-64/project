# streamlit_app.py
import streamlit as st
import tempfile
import os
from config import logger, LANGUAGE_CODES
from models.model_loader import load_translation_model
from document_handlers.readers import read_docx_enhanced, read_pdf_enhanced, read_pptx_enhanced
from document_handlers.translators import (
    translate_docx_preserve_exact_formatting, 
    translate_docx_xml_level,
    translate_pptx_preserve, 
    translate_pdf_preserve
)
from validation.validator import validate_formatting_preservation
from knowledge_base.kb_loader import KB_EN_TO_ZH
from utils.text_utils import nltk_available

# Initialize Streamlit app
st.set_page_config(page_title="Perfect Document Translator", layout="wide")

st.title("📘 Perfect Document Translator with Exact Formatting Preservation")
st.write("Upload a document (DOCX, PDF, PPTX) and translate it with CPU processing while preserving **exact** formatting including font sizes, bold, italic, alignment, and spacing.")

# Display system status
col1, col2 = st.columns(2)
with col1:
    st.info("✅ Running on CPU")

with col2:
    if nltk_available:
        st.success("✅ NLTK initialized successfully")
    else:
        st.warning("⚠️ Using fallback sentence tokenization")

# Initialize model
@st.cache_resource
def get_model():
    return load_translation_model()

try:
    model, tokenizer, device = get_model()
    st.sidebar.success("✅ Model loaded successfully")
except Exception as e:
    st.error(f"Failed to load translation model: {e}")
    st.stop()

# Sidebar for settings
with st.sidebar:
    st.header("Translation Settings")
    
    # CPU Status
    st.subheader("🖥️ System Status")
    st.info("Running on CPU")
    
    # Language mapping
    lang_options = {
        "Chinese (Mandarin)": "zh",
        "German": "de",
        "French": "fr",
        "Spanish": "es",
        "Italian": "it",
        "English": "en"
    }
    
    selected_lang = st.selectbox("Select target language:", list(lang_options.keys()))
    target_lang = lang_options[selected_lang]
    
    # Advanced options
    st.subheader("Advanced Options")
    enable_quality_check = st.checkbox("Enable quality validation", value=False)
    max_retries = st.slider("Max retries for failed translations", 1, 3, 2)
    chunk_size = st.slider("Text chunk size (characters)", 200, 800, 400)
    use_xml_method = st.checkbox("Use XML-level formatting preservation (most accurate)", value=True)
    max_timeout_seconds = st.slider("Per-chunk timeout (seconds)", 30, 300, 120)
    use_parallel = st.checkbox(
        "Use parallel processing", 
        value=False,
        help="⚠️ May cause memory issues. Use with caution on limited RAM systems."
    )

# File upload
file = st.file_uploader("Upload Document", type=["docx", "pdf", "pptx"])

if file is not None:
    st.info(f"📄 **File:** {file.name} ({file.size} bytes)")
    
    # Save temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.name)[1]) as tmp:
        tmp.write(file.read())
        tmp_path = tmp.name

    try:
        # Extract text based on file type
        with st.spinner("Extracting text from document..."):
            if file.name.lower().endswith(".docx"):
                text = read_docx_enhanced(tmp_path)
            elif file.name.lower().endswith(".pdf"):
                text = read_pdf_enhanced(tmp_path)
            elif file.name.lower().endswith(".pptx"):
                text = read_pptx_enhanced(tmp_path)
            else:
                st.error("Unsupported file type")
                st.stop()

        if not text or not text.strip():
            st.error("❌ Could not extract text from the document. Please check the file.")
            st.stop()

        st.success(f"✅ Successfully extracted {len(text)} characters")

        # Preview original text
        st.subheader("📑 Original Text Preview")
        st.text_area(
            label="Preview",
            value=text[:1000] + "..." if len(text) > 1000 else text,
            height=200,
            label_visibility="collapsed"
        )

        # Translate button
        if st.button("🚀 Translate Document", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()

            try:
                # Translate based on file type
                if file.name.lower().endswith(".docx"):
                    status_text.text("🔄 Translating DOCX with formatting preservation...")
                    
                    if use_xml_method:
                        translated_path = translate_docx_xml_level(tmp_path, target_lang, max_retries)
                    else:
                        translated_path = translate_docx_preserve_exact_formatting(tmp_path, target_lang, max_retries)
                    
                    if translated_path:
                        progress_bar.progress(1.0)
                        status_text.text("✅ Translation complete!")
                        
                        # Validation
                        validation = validate_formatting_preservation(tmp_path, translated_path)
                        
                        if validation['paragraph_count_match'] and validation['table_count_match']:
                            st.success("✅ Formatting preserved successfully!")
                        else:
                            st.warning("⚠️ Some formatting may not be perfectly preserved")
                            for issue in validation['issues']:
                                st.write(f"• {issue}")
                        
                        # Download button
                        with open(translated_path, "rb") as f:
                            st.download_button(
                                label="📥 Download Translated Document",
                                data=f,
                                file_name=f"translated_{file.name}",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )
                    else:
                        st.error("❌ Translation failed")

                elif file.name.lower().endswith(".pptx"):
                    status_text.text("🔄 Translating PPTX with formatting preservation...")
                    translated_path = translate_pptx_preserve(tmp_path, target_lang, max_retries)
                    
                    if translated_path:
                        progress_bar.progress(1.0)
                        status_text.text("✅ Translation complete!")
                        
                        with open(translated_path, "rb") as f:
                            st.download_button(
                                label="📥 Download Translated Presentation",
                                data=f,
                                file_name=f"translated_{file.name}",
                                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation"
                            )
                    else:
                        st.error("❌ Translation failed")

                else:  # PDF or other formats
                    status_text.text("🔄 Translating PDF with formatting preservation...")
                    translated_path = translate_pdf_preserve(tmp_path, target_lang, max_retries)
                    
                    if translated_path:
                        progress_bar.progress(1.0)
                        status_text.text("✅ Translation complete!")
                        
                        with open(translated_path, "rb") as f:
                            st.download_button(
                                label="📥 Download Translated Document",
                                data=f,
                                file_name=f"translated_{file.name}",
                                mime="application/pdf"
                            )
                    else:
                        st.error("❌ Translation failed")

            except Exception as e:
                st.error(f"❌ Translation failed: {str(e)}")
                logger.error(f"Translation error: {str(e)}", exc_info=True)

    finally:
        # Cleanup
        try:
            os.unlink(tmp_path)
        except:
            pass

# Display KB stats
if KB_EN_TO_ZH:
    st.sidebar.success(f"✅ Knowledge Base: {len(KB_EN_TO_ZH)} entries loaded")
else:
    st.sidebar.warning("⚠️ Knowledge Base: No entries loaded")

# Display usage tips
with st.expander("💡 Usage Tips"):
    st.write("""
    **Best Practices:**
    - For DOCX files, use XML-level formatting preservation (enabled by default)
    - For legal documents, ensure your knowledge base contains key terms
    - Start with smaller documents to test the translation quality
    - Adjust chunk size based on document complexity (smaller for complex text)
    
    **Performance Notes:**
    - CPU-only mode is slower but more stable
    - Large documents may take several minutes to translate
    - Enable parallel processing only if you have sufficient RAM
    """)

# Display model info
st.sidebar.subheader("Model Information")
st.sidebar.write(f"Model: facebook/m2m100_418M")
st.sidebar.write(f"Device: CPU")
st.sidebar.write(f"Tokenizer: M2M100Tokenizer")