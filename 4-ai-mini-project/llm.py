"""Groq LLM step. Never raises: always returns a usable dict."""
import json
import os
import re

import requests

DEFAULT_MODEL = "openai/gpt-oss-120b"
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"

SYSTEM_PROMPT = (
    "You are an insurance claims assistant. Check whether a claim is complete. "
    "Reply with ONLY a JSON object, no markdown, with keys: "
    '"status" ("Complete" or "Incomplete"), "missing_items" (list of strings), '
    '"summary" (one or two sentences), "follow_up_message" (short polite message '
    "to the claimant asking for what is missing, or empty string if complete)."
)


def build_prompt(claim: dict, rule_result: dict) -> str:
    return (
        "Claim details (JSON):\n"
        + json.dumps(claim, default=str, indent=2)
        + "\n\nRule-based check result (JSON):\n"
        + json.dumps(rule_result, default=str, indent=2)
        + "\n\nReturn the JSON object now."
    )


def extract_text(payload) -> str:
    """Pull the reply text out of an OpenAI/Groq-style response (tolerant)."""
    if isinstance(payload, str):
        return payload
    if not isinstance(payload, dict):
        return ""
    try:
        msg = payload["choices"][0]["message"]
        return msg.get("content") or msg.get("reasoning") or ""
    except (KeyError, IndexError, TypeError):
        pass
    for key in ("content", "text", "output", "response", "message"):
        val = payload.get(key)
        if isinstance(val, str):
            return val
        if isinstance(val, list) and val and isinstance(val[0], dict):
            return val[0].get("text", "")
    return ""


def parse_ai_json(text: str):
    """Find a JSON object inside text (handles ``` fences and extra prose)."""
    if not text:
        return None
    text = re.sub(r"```(?:json)?", "", text).strip()
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            if depth == 0:
                try:
                    obj = json.loads(text[start:i + 1])
                    if isinstance(obj, dict):
                        return obj
                except json.JSONDecodeError:
                    pass
                break
        start = text.find("{", start + 1)
    return None


def normalise(obj: dict, rule_result: dict) -> dict:
    """Map whatever keys the AI used onto our fixed schema."""
    def pick(*keys, default=None):
        for k in keys:
            if k in obj and obj[k] not in (None, ""):
                return obj[k]
        return default

    missing = pick("missing_items", "missing", "missing_documents", "missing_fields", default=[])
    if isinstance(missing, str):
        missing = [m.strip() for m in missing.split(",") if m.strip()]
    status = str(pick("status", "result", default=rule_result["status"])).strip().title()
    if status not in ("Complete", "Incomplete"):
        status = "Incomplete" if "incomplete" in status.lower() or missing else "Complete"
    return {
        "status": status,
        "missing_items": list(missing),
        "summary": str(pick("summary", "reason", "explanation", default="")),
        "follow_up_message": str(pick("follow_up_message", "message", "email", default="")),
    }


def analyze_claim(claim: dict, rule_result: dict, api_key=None, model=None,
                  base_url=None, timeout=30) -> dict:
    api_key = api_key or os.getenv("GROQ_API_KEY", "")
    model = model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)
    base_url = (base_url or os.getenv("GROQ_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")

    fallback = {
        "status": rule_result["status"],
        "missing_items": rule_result["missing_fields"] + rule_result["missing_documents"],
        "summary": "AI reply unavailable; showing rule-based result.",
        "follow_up_message": "",
        "ai_ok": False, "raw": "", "error": "",
    }
    if not api_key:
        fallback["error"] = "GROQ_API_KEY is not set."
        return fallback
    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_prompt(claim, rule_result)},
                ],
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        try:
            payload = resp.json()
        except ValueError:
            payload = resp.text
        raw = extract_text(payload)
    except requests.RequestException as exc:
        fallback["error"] = f"API error: {exc}"
        return fallback

    fallback["raw"] = raw
    obj = parse_ai_json(raw)
    if obj is None:
        fallback["summary"] = raw.strip()[:500] or fallback["summary"]
        fallback["error"] = "Reply was not valid JSON; showing text as-is."
        return fallback
    result = normalise(obj, rule_result)
    result.update(ai_ok=True, raw=raw, error="")
    return result
