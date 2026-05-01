from presidio_analyzer import AnalyzerEngine, RecognizerResult, Pattern, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine
from typing import List
import yaml
import os
import glob

from .tokenizer import token_store

class PIIAnalyzer:
    """
    Wraps Presidio to detect PII and replace it with semantic tokens.
    """
    def __init__(self):
        # Initialize Presidio engines. 
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self._load_custom_rules()
        
    def _load_custom_rules(self):
        """Loads custom regex rules from YAML files in the /rules directory."""
        rules_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'rules')
        yaml_files = glob.glob(os.path.join(rules_dir, '*.yaml')) + glob.glob(os.path.join(rules_dir, '*.yml'))
        
        for file_path in yaml_files:
            try:
                with open(file_path, 'r') as f:
                    config = yaml.safe_load(f)
                    if not config or 'rules' not in config:
                        continue
                    
                    for rule in config['rules']:
                        # Create a custom Presidio Recognizer
                        pattern = Pattern(
                            name=f"{rule['name']}_pattern",
                            regex=rule['regex'],
                            score=float(rule.get('score', 0.8))
                        )
                        recognizer = PatternRecognizer(
                            supported_entity=rule['entity_type'],
                            patterns=[pattern]
                        )
                        self.analyzer.registry.add_recognizer(recognizer)
                        print(f"Loaded custom rule: {rule['name']} ({rule['entity_type']})")
            except Exception as e:
                print(f"Failed to load rule file {file_path}: {e}")
        
    def analyze_and_tokenize(self, text: str, language: str = "en") -> str:
        """
        Analyzes text for PII, tokenizes the found entities, and returns the anonymized text.
        """
        if not text:
            return text

        # 1. Analyze text for PII
        results: List[RecognizerResult] = self.analyzer.analyze(
            text=text,
            language=language
        )

        if not results:
            return text

        # 2. Create custom operators for Presidio Anonymizer to use our TokenStore
        operators = {}
        for result in results:
            entity_type = result.entity_type
            real_value = text[result.start:result.end]
            
            # Generate or retrieve token for this real value
            token = token_store.get_or_create_token(real_value, entity_type)
            
            # Add an operator telling Presidio to replace this exact entity type with our token.
            # Presidio's 'replace' operator takes a new_value.
            # Note: since operators are per entity type, if multiple DIFFERENT emails exist, 
            # we need to be careful with Presidio's Anonymizer because it applies the operator to ALL entities of that type.
            # Wait, Presidio's standard anonymizer applies operators globally per entity_type.
            # To handle multiple unique values of the same entity type, we should do the replacement manually or using custom operator logic.
            pass

        # Filter out overlapping results, keeping the longest match
        results.sort(key=lambda x: (x.start, -(x.end - x.start)))
        filtered = []
        for r in results:
            # If it overlaps with the last added result, skip it (since we kept the longest)
            if filtered and r.start < filtered[-1].end:
                continue
            filtered.append(r)
            
        results = filtered
        # Sort remaining by start in reverse to replace from end-to-front safely
        results.sort(key=lambda x: x.start, reverse=True)
        
        anonymized_text = text
        for result in results:
            real_value = anonymized_text[result.start:result.end]
            token = token_store.get_or_create_token(real_value, result.entity_type)
            anonymized_text = anonymized_text[:result.start] + token + anonymized_text[result.end:]
            
        return anonymized_text

    def detokenize(self, text: str) -> str:
        """
        Replaces tokens with their original real values.
        """
        return token_store.detokenize_text(text)

# Global singleton
pii_analyzer = PIIAnalyzer()
