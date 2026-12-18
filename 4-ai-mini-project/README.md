# AI-52 Insurance Claim Completeness Checker

**Student:** Gadiraju Jhansi  |  **Programme:** T.I.M.E. Generative AI Placement Training

A Streamlit app that checks whether an insurance claim is complete. It runs a
rule-based check (required fields + required documents per claim type) and then
asks a Groq-hosted LLM for a summary and a polite follow-up message.

## Tech
Python, Streamlit, Pandas, Groq API (`openai/gpt-oss-120b`), pytest.

## How it works
1. `claims.json` (strict JSON) is loaded into a Pandas DataFrame.
2. `checker.py` finds missing fields and missing documents and gives a score.
3. `llm.py` sends the claim to Groq and parses the JSON reply. If the reply is
   missing, malformed or in a different shape, the app falls back to the
   rule-based result instead of crashing.

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env        # then put your GROQ_API_KEY in .env
streamlit run app.py
```

## Run tests
```bash
python -m pytest -q
```

## Deploy (Streamlit Cloud)
Main file: `4-ai-mini-project/app.py`. Add `GROQ_API_KEY` (and optionally
`GROQ_MODEL`) under Settings > Secrets.

## Files
| File | Purpose |
|---|---|
| app.py | Streamlit UI |
| checker.py | Rule-based completeness logic |
| llm.py | Groq call, tolerant JSON parsing, fallback |
| claims.json | Sample claims (strict JSON) |
| tests/ | pytest suite (checker, LLM parsing, app smoke test) |

## Known limits
Required-document lists are sample rules, not real insurer policy. The AI step
needs a valid Groq API key.
