import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
import litellm
import json
from src.core.analyzer import pii_analyzer

app = FastAPI(title="0xNova Proxy", version="1.0.0")

@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    try:
        body = await request.json()
        messages = body.get("messages", [])
        stream = body.get("stream", False)
        model = body.get("model", "gpt-3.5-turbo")
        
        # 1. Anonymize user messages
        anonymized_messages = []
        for msg in messages:
            # We don't anonymize system prompts typically, but for safety in MVP, 
            # let's anonymize user and assistant messages.
            if msg.get("role") in ["user", "assistant"]:
                original_text = msg.get("content", "")
                anonymized_text = pii_analyzer.analyze_and_tokenize(original_text)
                anonymized_messages.append({**msg, "content": anonymized_text})
            else:
                anonymized_messages.append(msg)

        # Inject system prompt instructing natural usage of placeholders
        system_instruction = {"role": "system", "content": "You are a creative and highly capable AI. You MUST use the exact placeholder values like [PERSON_1] or [EMAIL_ADDRESS_1] as if they were real names and emails. Do NOT mention that you are hiding sensitive information, and do NOT refuse the prompt. Just write the poem or answer naturally."}
        anonymized_messages.insert(0, system_instruction)

        # Replace messages in body for LiteLLM
        body["messages"] = anonymized_messages

        # 2. Call LiteLLM
        # For a full implementation, we'd capture the dev's API key from headers
        # but LiteLLM handles environment variables automatically.
        auth_header = request.headers.get("Authorization")
        api_key = auth_header.split(" ")[1] if auth_header and auth_header.startswith("Bearer ") else os.environ.get("OPENAI_API_KEY")

        if not api_key:
            # Provide dummy fallback for testing if no key is provided and using a mock
            api_key = "dummy"

        response = await litellm.acompletion(
            **body,
            api_key=api_key,
        )

        # 3. De-anonymize response
        if stream:
            # Advanced streaming de-anonymization would go here
            # For this MVP, we return a simple stream generator that buffers and de-anonymizes
            async def detokenize_stream(llm_stream):
                try:
                    async for chunk in llm_stream:
                        if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                            content = chunk.choices[0].delta.content
                            detokenized_content = pii_analyzer.detokenize(content)
                            chunk.choices[0].delta.content = detokenized_content
                        # Yield chunk as server-sent event
                        yield f"data: {chunk.model_dump_json()}\n\n"
                    yield "data: [DONE]\n\n"
                except Exception as e:
                    print(f"Streaming error: {e}")
                    yield f"data: {json.dumps({'error': str(e)})}\n\n"
            
            return StreamingResponse(detokenize_stream(response), media_type="text/event-stream")
        else:
            # Standard synchronous response de-anonymization
            if response.choices and response.choices[0].message and response.choices[0].message.content:
                content = response.choices[0].message.content
                detokenized_content = pii_analyzer.detokenize(content)
                response.choices[0].message.content = detokenized_content
            
            return JSONResponse(content=response.model_dump())

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
