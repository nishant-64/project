# knowledge_base/kb_loader.py
import json
import re
from difflib import get_close_matches
from config import logger, KB_FILES

def load_combined_kb(files):
    """
    Load and combine multiple KB files (corrected_manderin and traditional_manderin).
    Returns a combined dictionary mapping normalized English keys to Chinese values,
    with preference to the first loaded KB to avoid overwriting.
    """
    combined_kb = {}

    def normalize_key(s: str) -> str:
        return re.sub(r"\s+", " ", s.strip().lower())

    for kb_path in files:
        try:
            with open(kb_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        en = item.get("English") or item.get("english") or item.get("source")
                        zh = item.get("Simplified_Chinese") or item.get("simplified_chinese") or item.get("Traditional_Chinese") or item.get("traditional_chinese") or item.get("target")
                        if en and zh:
                            key = normalize_key(en)
                            if key not in combined_kb:
                                combined_kb[key] = zh
        except Exception as e:
            logger.warning(f"KB load failed for {kb_path}: {e}")
    
    return combined_kb

# Initialize KB global
KB_EN_TO_ZH = load_combined_kb(KB_FILES)

def kb_lookup_fuzzy(key: str, cutoff=0.85):
    if not key:
        return None
    nk = re.sub(r"\s+", " ", key.strip().lower())
    if nk in KB_EN_TO_ZH:
        return KB_EN_TO_ZH[nk]
    # fuzzy match keys
    matches = get_close_matches(nk, KB_EN_TO_ZH.keys(), n=1, cutoff=cutoff)
    if matches:
        return KB_EN_TO_ZH[matches[0]]
    return None