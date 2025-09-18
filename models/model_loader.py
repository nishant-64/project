# models/model_loader.py
import torch
from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer
from config import MODEL_NAME, logger

class TranslationModel:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.device = None
        self._load_model()
    
    def _load_model(self):
        """Load the M2M100 translation model"""
        try:
            self.tokenizer = M2M100Tokenizer.from_pretrained(MODEL_NAME)
            self.model = M2M100ForConditionalGeneration.from_pretrained(MODEL_NAME)
            self.device = "cpu"
            self.model.to(self.device)
            logger.info(f"Successfully loaded model {MODEL_NAME} on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load model on CPU: {e}")
            raise e
    
    def get_model(self):
        return self.model, self.tokenizer, self.device

# Global model instance
translation_model_instance = None

def load_translation_model():
    """Get or create the global translation model instance"""
    global translation_model_instance
    if translation_model_instance is None:
        translation_model_instance = TranslationModel()
    return translation_model_instance.get_model()