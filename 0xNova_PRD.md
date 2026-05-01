# 0xNova: Pluggable PII-Safe LLM Gateway
Product Requirements Document • v1.1
Status: Draft
Target: AI Engineers / SDE
Deployment: Local / Dev Machine
License: Open Source (MIT)

## 1. Executive Summary
Every production application that integrates LLMs today faces a hidden compliance risk: sensitive user data — names, emails, phone numbers, IPs, medical information — flows directly into prompts sent to third-party providers like Anthropic or OpenAI.

0xNova is a pluggable, locally-deployed LLM gateway that intercepts all LLM requests, anonymizes PII before they leave the machine, and de-anonymizes responses before returning them to the application. The app continues to work normally. The LLM provider never sees real user data.

## 2. Problem Statement
**The Core Risk:** Transmitting raw PII to third-party models violates GDPR, HIPAA, and enterprise NDAs.
**Existing Solutions Fail:** App-level sanitization is inconsistent; Provider privacy features still require data transmission; On-prem LLMs are expensive and lower quality.

## 3. Product Overview
### 3.1 What 0xNova Does
0xNova sits between your application and any LLM provider as an OpenAI-compatible proxy. It is a drop-in replacement — your app changes only its base URL and API key.
`App → 0xNova Gateway → [Detect PII] → [Tokenize] → LLM Provider → [De-tokenize] → App`

### 3.2 Core Capabilities
* **PII Detection:** Powered by Microsoft Presidio (NER + regex), detects 20+ entity types.
* **Reversible Tokenization:** Replaces real values with structured, context-aware placeholder tokens.
  * *Example:* `john@acme.com` → `[EMAIL_REF_01]`
* **De-anonymization:** Restores real values in responses using strict exact matching. Hidden system prompts instruct the LLM to preserve token formatting.
* **Provider Routing:** Swap LLM providers via a single env var via LiteLLM.
* **Pluggable Rules:** Add or modify masking rules via YAML config, hot-reloaded.
* **Dry-Run / Audit Mode (New):** Pass `X-0xNova-Mode: dry-run` header to log what *would* be masked without actually masking, allowing developers to tune confidence thresholds safely.

### 3.3 What Makes 0xNova Different
* **Context-Aware Tokens:** Unlike UUIDs or generic `[REDACTED]` tags which break LLM reasoning, 0xNova uses semantic placeholders (e.g., `[NAME_MALE_01]`) so the LLM retains necessary context.
* **Full-loop coverage:** Intercepts both outbound requests and inbound responses.
* **Zero app changes:** OpenAI-compatible API. Standard SDKs work by just changing the `base_url`.

## 4. Architecture
### 4.1 System Components
* **LiteLLM Proxy:** Core HTTP proxy layer.
* **Presidio Analyzer:** Local PII detection engine.
* **Tokenizer & Store:** SQLite (default for local dev) or Redis (production). Maps tokens ↔ real values.
* **De-anonymizer:** Scans LLM responses for known tokens.

### 4.2 Tech Stack
* **Proxy Core:** LiteLLM
* **PII Detection:** Microsoft Presidio
* **Token Store:** In-memory / SQLite (Default) or Redis (Production)
* **Plugin System:** Python
* **Deployment:** Docker Compose

## 5. Known Challenges & Mitigations
### 5.1 Performance & Latency
* Async processing runs detection concurrently with request validation. Chunked scanning for large prompts.

### 5.2 Streaming Responses
* **Mitigation:** Sliding window approach. The buffer is only triggered when a potential token marker (e.g., `[`) is detected. This ensures zero latency penalty for normal text while safely catching tokens split across stream chunks.

### 5.3 False Positives & Negatives
* Configurable confidence thresholds. Allowlist support. Custom regex plugins for domain-specific PII.

### 5.4 Token Store Architecture (Updated)
* Defaulting to SQLite / In-memory reduces developer friction for local setups. Redis is supported as an optional backend for multi-worker deployments.
* Tokens are structured placeholders, NEVER UUIDs, to preserve LLM tokenization efficiency and reasoning capability.

## 6. Feature Specifications
### 6.1 Plugin System
Drop a `.py` file in `/rules` for auto-discovery of custom detection/anonymization logic.

### 6.2 Python SDK
Standard `openai` SDK works perfectly just by modifying `base_url` and `api_key`. An optional `oxnova` SDK is provided strictly for debugging utilities (e.g., `decode_tokens()` for local inspection).

## 7. Future Roadmap
* Visual editor for regex rules (v1.1)
* Multimodal PII detection (v1.2)
* Cloud deployment configurations (v2.0)
