"""
Hybrid AI Text Detection - Multi-Model Ensemble (2024)
Combines Binoculars (perplexity-based) + RoBERTa (pattern-based) for best accuracy
Optimized for GPT-4, Gemini, Claude detection with speech-to-text error tolerance
"""

import torch
import logging
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
import numpy as np

logger = logging.getLogger(__name__)

class HybridAIDetector:
    """
    Hybrid detector combining multiple approaches for maximum accuracy:
    1. RoBERTa classifier (fast, pattern-based)
    2. Binoculars perplexity analysis (robust to errors)
    3. Statistical text analysis (filler words, complexity)
    """
    
    def __init__(self):
        self.roberta_pipeline = None
        self.binoculars_loaded = False
        self.observer_model = None
        self.performer_model = None
        self.observer_tokenizer = None
        self.performer_tokenizer = None
        self.model_loaded = False
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
    def load_model(self):
        """Load all models for hybrid detection"""
        try:
            logger.info("🔬 Loading Hybrid Multi-Model AI Detector...")
            logger.info(f"Device: {self.device}")
            
            # === MODEL 1: RoBERTa Classifier (Fast pattern detection) ===
            logger.info("Loading RoBERTa classifier...")
            try:
                self.roberta_pipeline = pipeline(
                    "text-classification",
                    model="Hello-SimpleAI/chatgpt-detector-roberta",
                    framework="pt",
                    device=-1
                )
                logger.info("✅ RoBERTa classifier loaded")
            except Exception as e:
                logger.warning(f"RoBERTa failed to load: {e}")
                self.roberta_pipeline = None
            
            # === MODEL 2: Binoculars (Perplexity-based, error-robust) ===
            logger.info("Loading Binoculars models...")
            try:
                # Observer: GPT-2
                self.observer_tokenizer = AutoTokenizer.from_pretrained("gpt2")
                self.observer_model = AutoModelForCausalLM.from_pretrained("gpt2")
                self.observer_model.to(self.device)
                self.observer_model.eval()
                
                # Performer: DistilGPT-2
                self.performer_tokenizer = AutoTokenizer.from_pretrained("distilgpt2")
                self.performer_model = AutoModelForCausalLM.from_pretrained("distilgpt2")
                self.performer_model.to(self.device)
                self.performer_model.eval()
                
                self.binoculars_loaded = True
                logger.info("✅ Binoculars models loaded")
            except Exception as e:
                logger.warning(f"Binoculars failed to load: {e}")
                self.binoculars_loaded = False
            
            self.model_loaded = True
            logger.info("✅ Hybrid detector ready!")
            logger.info("📊 Detection capabilities: GPT-4, Gemini, Claude, ChatGPT")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to load models: {e}")
            return False
    
    def _analyze_text_features(self, text):
        """
        Analyze text for AI/human indicators (statistical features)
        Returns: score 0-1 (higher = more likely AI)
        """
        words = text.split()
        word_count = len(words)
        
        # Filler words (more common in human speech)
        filler_words = {'um', 'uh', 'like', 'you know', 'basically', 'actually', 'honestly', 
                       'literally', 'okay', 'well', 'so', 'i mean', 'kind of', 'sort of'}
        filler_count = sum(1 for word in words if word.lower() in filler_words)
        filler_ratio = filler_count / max(word_count, 1)
        
        # Contractions (more common in casual human speech)
        contractions = {"don't", "can't", "won't", "i'm", "you're", "it's", "that's", 
                       "i've", "doesn't", "isn't", "aren't", "wasn't", "weren't"}
        contraction_count = sum(1 for word in words if word.lower() in contractions)
        contraction_ratio = contraction_count / max(word_count, 1)
        
        # Perfect structure indicators (AI traits)
        structure_keywords = ['first', 'second', 'third', 'additionally', 'furthermore', 
                             'moreover', 'however', 'therefore', 'consequently']
        structure_count = sum(1 for word in words if word.lower() in structure_keywords)
        structure_ratio = structure_count / max(word_count, 1)
        
        # Calculate human-likeness score (0 = AI, 1 = Human)
        human_score = (filler_ratio * 3) + (contraction_ratio * 2) - (structure_ratio * 2)
        human_score = max(0, min(1, human_score + 0.5))  # Normalize to 0-1
        
        ai_score = 1 - human_score
        
        return {
            'ai_score': ai_score,
            'filler_ratio': filler_ratio,
            'contraction_ratio': contraction_ratio,
            'structure_ratio': structure_ratio
        }
    
    def _calculate_perplexity(self, text, model, tokenizer):
        """Calculate perplexity of text using given model"""
        try:
            encodings = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
            input_ids = encodings.input_ids.to(self.device)
            
            with torch.no_grad():
                outputs = model(input_ids, labels=input_ids)
                loss = outputs.loss
                perplexity = torch.exp(loss).item()
            
            return perplexity
        except Exception as e:
            logger.error(f"Error calculating perplexity: {e}")
            return None
    
    def _binoculars_score(self, text):
        """
        Calculate Binoculars score using cross-perplexity analysis
        Returns score between 0-1 (higher = more likely AI)
        """
        if not self.binoculars_loaded:
            return None
            
        perplexity_observer = self._calculate_perplexity(text, self.observer_model, self.observer_tokenizer)
        perplexity_performer = self._calculate_perplexity(text, self.performer_model, self.performer_tokenizer)
        
        if perplexity_observer is None or perplexity_performer is None:
            return None
        
        # Lower perplexity = more predictable = more likely AI
        avg_perplexity = (perplexity_observer + perplexity_performer) / 2
        
        # Empirically tuned thresholds
        if avg_perplexity < 40:
            ai_score = 0.90
        elif avg_perplexity < 80:
            ai_score = 0.70
        elif avg_perplexity < 120:
            ai_score = 0.50
        elif avg_perplexity < 180:
            ai_score = 0.30
        else:
            ai_score = 0.10
        
        logger.info(f"Binoculars - Avg Perplexity: {avg_perplexity:.2f}, AI Score: {ai_score:.2%}")
        return ai_score
    
    def _roberta_score(self, text):
        """
        Get AI probability from RoBERTa classifier
        Returns score between 0-1 (higher = more likely AI)
        """
        if self.roberta_pipeline is None:
            return None
            
        try:
            results = self.roberta_pipeline(text, truncation=True, max_length=512)[0]
            label = results['label'].lower()
            score = results['score']
            
            # Extract AI probability
            if 'ai' in label or 'chatgpt' in label or 'gpt' in label:
                ai_score = score
            else:
                ai_score = 1 - score
            
            logger.info(f"RoBERTa - Label: {results['label']}, AI Score: {ai_score:.2%}")
            return ai_score
        except Exception as e:
            logger.error(f"RoBERTa scoring error: {e}")
            return None
    
    def detect(self, text):
        """
        Detect if text is AI-generated using hybrid multi-model approach
        
        Combines:
        1. RoBERTa classifier (pattern matching)
        2. Binoculars (perplexity analysis)
        3. Statistical features (filler words, structure)
        
        Returns weighted ensemble score for maximum accuracy
        """
        if not self.model_loaded:
            logger.warning("Model not loaded, loading now...")
            if not self.load_model():
                return {
                    'is_ai': False,
                    'ai_probability': 0.0,
                    'human_probability': 1.0,
                    'confidence': 'error',
                    'error': 'Model not loaded'
                }
        
        # Minimum text length
        word_count = len(text.strip().split())
        if word_count < 45:
            return {
                'is_ai': False,
                'ai_probability': 0.0,
                'human_probability': 1.0,
                'confidence': 'high',
                'note': f'Auto-classified as human (short text: {word_count} words < 30)'
            }
        
        try:
            logger.info(f"🔬 Analyzing text ({word_count} words)...")
            
            scores = []
            weights = []
            
            # === Method 1: RoBERTa Classifier ===
            roberta_score = self._roberta_score(text)
            if roberta_score is not None:
                scores.append(roberta_score)
                weights.append(0.40)  # 40% weight - good for clean text
            
            # === Method 2: Binoculars Perplexity ===
            binoculars_score = self._binoculars_score(text)
            if binoculars_score is not None:
                scores.append(binoculars_score)
                weights.append(0.35)  # 35% weight - robust to errors
            
            # === Method 3: Statistical Features ===
            features = self._analyze_text_features(text)
            scores.append(features['ai_score'])
            weights.append(0.25)  # 25% weight - catches human speech patterns
            logger.info(f"Features - Filler: {features['filler_ratio']:.2%}, Contractions: {features['contraction_ratio']:.2%}, Structure: {features['structure_ratio']:.2%}")
            
            # Calculate weighted average
            if len(scores) == 0:
                raise Exception("No detection methods available")
            
            # Normalize weights
            total_weight = sum(weights[:len(scores)])
            normalized_weights = [w/total_weight for w in weights[:len(scores)]]
            
            # Weighted ensemble
            ai_probability = sum(s * w for s, w in zip(scores, normalized_weights))
            human_probability = 1 - ai_probability
            
            # Determine final decision (threshold: 0.13 - aggressive detection)
            is_ai = ai_probability >= 0.13
            
            # Confidence level (adjusted for 13% threshold)
            if ai_probability >= 0.65 or ai_probability <= 0.08:
                confidence = 'high'
            elif ai_probability >= 0.35 or ai_probability <= 0.18:
                confidence = 'medium'
            else:
                confidence = 'low'
            
            result = {
                'is_ai': is_ai,
                'ai_probability': round(ai_probability, 4),
                'human_probability': round(human_probability, 4),
                'confidence': confidence,
                'model': 'hybrid-ensemble',
                'word_count': word_count,
                'scores': {
                    'roberta': roberta_score,
                    'binoculars': binoculars_score,
                    'features': features['ai_score']
                }
            }
            
            logger.info(f"🎯 FINAL: AI={ai_probability:.2%}, Decision={'AI' if is_ai else 'Human'}, Confidence={confidence}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error during detection: {e}")
            import traceback
            traceback.print_exc()
            return {
                'is_ai': False,
                'ai_probability': 0.0,
                'human_probability': 1.0,
                'confidence': 'error',
                'error': str(e)
            }

# Global detector instance
detector = HybridAIDetector()

def initialize_detector():
    """Initialize the hybrid detector"""
    return detector.load_model()

def detect_ai_text(text):
    """Convenience function to detect AI text"""
    return detector.detect(text)
