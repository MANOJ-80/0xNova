from typing import Dict, Optional
import uuid

class TokenStore:
    """
    A simple in-memory token store for 0xNova mapping real values to tokens.
    In a production setup, this would be backed by Redis or SQLite.
    """
    def __init__(self):
        self.real_to_token: Dict[str, str] = {}
        self.token_to_real: Dict[str, str] = {}
        self.type_counters: Dict[str, int] = {}

    def get_or_create_token(self, real_value: str, entity_type: str) -> str:
        """
        Returns an existing token for a real value, or creates a new one.
        Tokens look like [EMAIL_ADDRESS_1] to preserve LLM context.
        """
        if real_value in self.real_to_token:
            return self.real_to_token[real_value]

        # Generate a new token
        if entity_type not in self.type_counters:
            self.type_counters[entity_type] = 0
        self.type_counters[entity_type] += 1
        
        token = f"[{entity_type}_{self.type_counters[entity_type]}]"
        
        # Store mappings
        self.real_to_token[real_value] = token
        self.token_to_real[token] = real_value
        
        return token

    def get_real_value(self, token: str) -> Optional[str]:
        """Returns the real value for a given token, or None if not found."""
        return self.token_to_real.get(token)

    def detokenize_text(self, text: str) -> str:
        """
        Replaces all tokens in the text with their real values.
        Since tokens are of format [TYPE_X], we can iterate through the known tokens
        and replace them.
        """
        detokenized_text = text
        # Simple exact replacement. For safety, sorting by length of token desc can help,
        # but tokens are strictly formatted here so overlap is unlikely.
        for token, real_val in self.token_to_real.items():
            detokenized_text = detokenized_text.replace(token, real_val)
        return detokenized_text

# Global singleton store for simplicity in MVP
token_store = TokenStore()
