from src.core.analyzer import pii_analyzer
from src.core.tokenizer import token_store

def test_pipeline():
    print("--- 0xNova Core Pipeline Test ---")
    
    original_prompt = "My name is John Doe and my email is john.doe@example.com. Our secret project is PROJ-842. My ID is EMPTX9021."
    print(f"Original Prompt: {original_prompt}")
    
    # 1. Anonymize
    print("\n[Intercepting and Tokenizing...]")
    anonymized_prompt = pii_analyzer.analyze_and_tokenize(original_prompt)
    print(f"Anonymized Prompt: {anonymized_prompt}")
    
    # Verify Tokens
    print("\nToken Store Mapping:")
    for token, real_val in token_store.token_to_real.items():
        print(f"  {token} -> {real_val}")
        
    # Mock LLM Response that includes tokens
    print("\n[Mocking LLM Response...]")
    mock_llm_response = f"Hello. I understand that your name is {token_store.real_to_token.get('John Doe', '[NAME_1]')} and your email is {token_store.real_to_token.get('john.doe@example.com', '[EMAIL_1]')}. I will keep this safe."
    print(f"Raw LLM Output (Seen by Provider): {mock_llm_response}")
    
    # 2. De-anonymize
    print("\n[De-anonymizing Response...]")
    final_output = pii_analyzer.detokenize(mock_llm_response)
    print(f"Final App Output: {final_output}")

if __name__ == "__main__":
    test_pipeline()
