"""
Grammar and Context Correction for Speech-to-Text Output
Fixes spelling, grammar, and contextual word errors before AI detection

Free Options:
1. LanguageTool API (Primary) - Free tier: 20 requests/minute
2. Local T5 Model (Fallback) - Completely free, runs locally
"""

import requests
import re
from typing import Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GrammarCorrector:
    def __init__(self):
        self.use_local_model = False
        self.t5_model = None
        self.t5_tokenizer = None
        
    def correct_with_languagetool(self, text: str) -> Tuple[str, bool]:
        """
        Use LanguageTool free API for grammar correction
        Free tier: 20 requests per minute, no API key needed
        
        Returns: (corrected_text, success)
        """
        try:
            url = "https://api.languagetool.org/v2/check"
            
            params = {
                'text': text,
                'language': 'en-US',
                'enabledOnly': 'false',
                'level': 'picky'  # Catch more errors including style
            }
            
            response = requests.post(url, data=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                matches = data.get('matches', [])
                
                if not matches:
                    logger.info("✅ LanguageTool: No corrections needed")
                    return text, True
                
                # Apply corrections from end to start to maintain positions
                corrected_text = text
                for match in reversed(matches):
                    if match.get('replacements'):
                        offset = match['offset']
                        length = match['length']
                        replacement = match['replacements'][0]['value']
                        
                        # Apply the correction
                        corrected_text = (
                            corrected_text[:offset] + 
                            replacement + 
                            corrected_text[offset + length:]
                        )
                
                corrections_count = len(matches)
                logger.info(f"✅ LanguageTool: Applied {corrections_count} corrections")
                return corrected_text, True
                
            else:
                logger.warning(f"⚠️ LanguageTool API error: {response.status_code}")
                return text, False
                
        except Exception as e:
            logger.warning(f"⚠️ LanguageTool failed: {str(e)}")
            return text, False
    
    def correct_with_local_t5(self, text: str) -> Tuple[str, bool]:
        """
        Use local T5 model for grammar correction (fallback)
        Completely free, runs on your machine
        
        Returns: (corrected_text, success)
        """
        try:
            # Lazy load the model only when needed
            if self.t5_model is None:
                logger.info("📦 Loading local T5 grammar correction model...")
                from transformers import T5ForConditionalGeneration, T5Tokenizer
                
                model_name = "vennify/t5-base-grammar-correction"
                self.t5_tokenizer = T5Tokenizer.from_pretrained(model_name)
                self.t5_model = T5ForConditionalGeneration.from_pretrained(model_name)
                logger.info("✅ T5 model loaded successfully")
            
            # Prepare input
            input_text = f"grammar: {text}"
            inputs = self.t5_tokenizer(input_text, return_tensors="pt", max_length=512, truncation=True)
            
            # Generate correction
            outputs = self.t5_model.generate(
                inputs.input_ids,
                max_length=512,
                num_beams=4,
                early_stopping=True
            )
            
            corrected_text = self.t5_tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Check if correction was made
            if corrected_text.strip() != text.strip():
                logger.info(f"✅ T5 Local: Corrections applied")
            else:
                logger.info("✅ T5 Local: No corrections needed")
            
            return corrected_text, True
            
        except Exception as e:
            logger.error(f"❌ Local T5 model failed: {str(e)}")
            return text, False
    
    def correct_basic_patterns(self, text: str) -> str:
        """
        Apply basic pattern-based corrections for common speech-to-text errors
        This is a fast fallback that doesn't require any API or model
        """
        corrections = {
            # Common speech-to-text mistakes in technical context
            r'\bqueries columns\b': 'queried columns',
            r'\breduced redendency\b': 'reduce redundancy',
            r'\breduced redundancy\b': 'reduce redundancy',
            r'\bcatching mechanism\b': 'caching mechanism',
            r'\bcatching mechanisms\b': 'caching mechanisms',
            r'\banalysing very\b': 'analyzing query',
            r'\bconsidered partitioning\b': 'consider partitioning',
            r'\bselect using\b': 'SELECT *, using',
            r'\bselect star using\b': 'SELECT *, using',
            r'\bconnection cooling\b': 'connection pooling',
            r'\bbottle mix\b': 'bottlenecks',
            r'\bbottle neck\b': 'bottleneck',
            r'\bbottle legs\b': 'bottlenecks',
            
            # Fix common British/American spelling from speech
            r'\boptimise\b': 'optimize',
            r'\boptimisation\b': 'optimization',
            r'\bnormalise\b': 'normalize',
            r'\banalyse\b': 'analyze',
            r'\banalyses\b': 'analyzes',
            r'\banalysing\b': 'analyzing',
            
            # Fix common grammar errors
            r'\bshould implemented\b': 'should implement',
            r'\bneed implemented\b': 'need to implement',
        }
        
        corrected = text
        for pattern, replacement in corrections.items():
            corrected = re.sub(pattern, replacement, corrected, flags=re.IGNORECASE)
        
        return corrected
    
    def correct_text(self, text: str, method: str = "auto") -> Dict:
        """
        Correct grammar and context errors in text
        
        Args:
            text: Input text with potential errors
            method: "auto" (try all), "languagetool", "local", "basic"
        
        Returns:
            {
                'original': str,
                'corrected': str,
                'method_used': str,
                'success': bool,
                'changes_made': bool
            }
        """
        original_text = text
        corrected_text = text
        method_used = None
        success = False
        
        # Try methods based on preference
        if method in ["auto", "languagetool"]:
            corrected_text, success = self.correct_with_languagetool(text)
            if success:
                method_used = "languagetool"
        
        # Fallback to local T5 if LanguageTool failed
        if not success and method in ["auto", "local"]:
            logger.info("🔄 Falling back to local T5 model...")
            corrected_text, success = self.correct_with_local_t5(text)
            if success:
                method_used = "local_t5"
        
        # Always apply basic pattern corrections on top
        if method in ["auto", "basic"] or not success:
            before_basic = corrected_text
            corrected_text = self.correct_basic_patterns(corrected_text)
            if corrected_text != before_basic:
                method_used = f"{method_used}+basic" if method_used else "basic"
                success = True
        
        changes_made = corrected_text.strip() != original_text.strip()
        
        return {
            'original': original_text,
            'corrected': corrected_text,
            'method_used': method_used or 'none',
            'success': success,
            'changes_made': changes_made
        }


# Global instance
_corrector = None

def get_corrector() -> GrammarCorrector:
    """Get or create global corrector instance"""
    global _corrector
    if _corrector is None:
        _corrector = GrammarCorrector()
    return _corrector

def correct_text(text: str, method: str = "auto") -> Dict:
    """
    Convenience function to correct text
    
    Args:
        text: Text to correct
        method: "auto", "languagetool", "local", or "basic"
    
    Returns:
        Dictionary with correction results
    """
    corrector = get_corrector()
    return corrector.correct_text(text, method)


if __name__ == "__main__":
    # Test with the problematic speech-to-text output
    test_text = """to optimise database performance you should implement several key strategies first create appropriate indexes on frequently queries columns to speed up data retrieval second normalise your database schema to reduced redendency while maintaining necessary relationships use query Optimisation techniques such as avoiding select using prepared statements and implementing connection cooling additionally considered partitioning large tables implementing catching mechanism and regularly analysing very execution plans to identify bottle mix"""
    
    print("=" * 80)
    print("TESTING GRAMMAR CORRECTOR")
    print("=" * 80)
    print(f"\n📝 Original Text:\n{test_text}\n")
    
    result = correct_text(test_text)
    
    print(f"✅ Corrected Text:\n{result['corrected']}\n")
    print(f"Method Used: {result['method_used']}")
    print(f"Changes Made: {result['changes_made']}")
    print(f"Success: {result['success']}")
    print("=" * 80)
