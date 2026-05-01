# 0xNova: Pluggable PII-Safe LLM Gateway

0xNova intercepts LLM requests, dynamically masks sensitive user PII with semantic tokens (like `[PERSON_1]`), routes them to OpenAI/Anthropic via LiteLLM, and restores the real values in the AI's response before returning it to the user. 

Your application's data never hits a third-party server. Zero code changes required for your main app—just swap the base URL in your OpenAI SDK.

## Quick Start (Local MVP)

### 1. Requirements
- Python 3.11+
- An OpenAI API Key (or other provider supported by LiteLLM)

### 2. Setup
Clone the repo and run the initialization:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 3. Run the Demo
We've included a Streamlit UI chatbot that talks exclusively to the local 0xNova proxy. To test it out end-to-end:

```bash
# Export your real OpenAI API key so LiteLLM can forward the sanitized prompts
export OPENAI_API_KEY="sk-your-openai-key"

# Start both the 0xNova proxy (port 4000) and the UI (port 8501)
./start.sh
```

Now, open `http://localhost:8501` in your browser. Type something like:
> *"My credit card is 4111-2222-3333-4444 and my email is john.smith@acme.com."*

0xNova will intercept it, mask it, send `[CREDIT_CARD_1]` to OpenAI, and unmask it when OpenAI responds!

---

### Project Structure
- `src/api/server.py`: The FastAPI server exposing `/v1/chat/completions`.
- `src/core/analyzer.py`: The Microsoft Presidio wrapper that detects PII.
- `src/core/tokenizer.py`: The local dictionary mapping real PII to placeholders (`[PERSON_1]`).
- `tests/test_mock.py`: A CLI test to verify PII detection overlaps and mapping without hitting an actual LLM.
- `demo/app.py`: The Streamlit Chatbot UI used to showcase 0xNova.

### How to use with existing Python Apps
Just change your `OpenAI` client instantiation:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:4000/v1", # Point to 0xNova Proxy
    api_key="your-api-key-here"          # Kept intact by proxy
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello, my email is secret@company.com"}]
)
print(response.choices[0].message.content)
```