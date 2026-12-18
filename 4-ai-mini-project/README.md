# AI-52 Insurance Claim Completeness Checker

**Student:** Gadiraju Jhansi
**Programme:** T.I.M.E. Generative AI Placement Training
**Project:** AI-52 Insurance Claim Completeness Checker

## Live App
https://jhansi-ai52-claim-checker.streamlit.app

## GitHub Repository
https://github.com/jhansigadiraju2006/MY_AI_PORTFOLIO_44111118/tree/main/4-ai-mini-project

## About
A Streamlit app that checks whether an insurance claim is complete. It runs a
rule-based check (required fields and required documents for each claim type)
and then asks an AI model (Groq) for a short summary and a polite follow-up
message to the claimant.

## Features
- Loads claims from a strict JSON file (`claims.json`), or upload your own JSON
- Shows total, complete and incomplete claims
- Rule-based completeness score for each claim
- "Check with AI" button: AI status, summary, missing items and follow-up message
- Safe fallback: if the AI reply is missing or in a different format, the app
  shows the rule-based result instead of crashing

## Tech Stack
Python, Streamlit, Pandas, Requests, python-dotenv, Groq API
(model `openai/gpt-oss-120b`), pytest

## Project Structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit user interface |
| `checker.py` | Rule-based completeness logic |
| `llm.py` | Groq API call, tolerant JSON parsing, fallback |
| `claims.json` | Sample claims data (strict JSON) |
| `tests/` | pytest tests for checker, AI parsing and the app |
| `requirements.txt` | Python packages |
| `.env.example` | Template for environment variables |

## Run Locally
```bash
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and add your Groq API key:
```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```
Start the app:
```bash
streamlit run app.py
```

## Run Tests
```bash
python -m pytest -q
```

## Deploy on Streamlit Cloud
- Main file path: `4-ai-mini-project/app.py`
- Add the key under **Settings > Secrets**:
```toml
GROQ_API_KEY = "your_groq_api_key_here"
GROQ_MODEL = "openai/gpt-oss-120b"
```

## How to Use
1. Open the live app.
2. Pick a claim from the dropdown.
3. Read the rule-based result (status, score, missing fields and documents).
4. Click **Check with AI** to get the AI summary and follow-up message.

## Limitations
- Required-document lists are sample rules, not real insurer policy.
- The AI step needs a valid Groq API key.
