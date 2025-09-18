# config.py
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Model configuration
MODEL_NAME = "facebook/m2m100_418M"

# Translation settings
DEFAULT_MAX_RETRIES = 2
DEFAULT_CHUNK_SIZE = 400
DEFAULT_MAX_TIMEOUT = 120

# Language code mapping for M2M100
LANGUAGE_CODES = {
    "zh": "zh",  # Chinese
    "de": "de",  # German
    "fr": "fr",  # French
    "es": "es",  # Spanish
    "it": "it",  # Italian
    "en": "en"   # English
}

# Knowledge base file paths
KB_FILES = [
    "corrected_mandarine/corrected_mandarine.json",
    "corrected_mandarine/Traditional_manderin.json"
]

# Time patterns for preservation
TIME_PATTERNS = [
    (r'\b(\d{1,2}:\d{2}\s?(?:am|pm|AM|PM))\b', "__TIME_COLON_%d__"),
    (r'\b(\d{1,2}\s?(?:am|pm|AM|PM))\b', "__TIME_%d__"),
    (r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b', "__MONTH_%d__"),
]