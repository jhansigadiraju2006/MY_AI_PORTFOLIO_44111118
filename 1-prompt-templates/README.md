# AI Mini-Project

This folder contains my individual Generative AI mini-project, AI-52 Insurance Claim Completeness Checker, a Streamlit app that checks whether an insurance claim is complete.

## Contents

- Source code: [app.py](./app.py) (Streamlit interface), [checker.py](./checker.py) (rule-based completeness checks) and [llm.py](./llm.py) (Groq AI summary and follow-up message with a safe fallback).
- Sample data in strict JSON format: [claims.json](./claims.json).
- [tests](./tests), pytest tests for the checker, the AI reply parsing and the app.
- Live app: [https://jhansi-ai52-claim-checker.streamlit.app](https://jhansi-ai52-claim-checker.streamlit.app)

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Add `GROQ_API_KEY` to a `.env` file first (see [.env.example](./.env.example)).
