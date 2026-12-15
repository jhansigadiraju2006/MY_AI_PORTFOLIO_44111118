"""Groq API layer. The LLM only writes text; it never decides completeness.

Safeguards in this module:
  * descriptions are redacted (names, policy numbers, phones ...) before any API call
  * only the fields a prompt needs are sent (never the whole CSV, never claim_id)
  * every AI output is parsed and validated; bad output raises InvalidAIOutput
  * AI text containing decision words (approve/reject ...) or accusations is blocked
  * request messages that add documents outside the rules table are replaced by a template
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import groq
from groq import Groq

import checker
from redact import redact

PROMPT_DIR = Path(__file__).parent / "prompts"
DEFAULT_MODEL = "llama-3.3-70b-versatile"
MAX_DESCRIPTION_CHARS = 1500

_DECISION = re.compile(
    r"\b(approv\w*|reject\w*|declin\w*|deny|denied|denial|eligib\w*|ineligible|payable|payout|settle\w*|sanction\w*|genuine)\b",
    re.I,
)
_ACCUSATION = re.compile(
    r"\b(fraud\w*|fake\w*|lie|lies|lied|lying|liar|false\w*|suspicious|suspect\w*|dishonest\w*|mislead\w*|"
    r"misrepresent\w*|forg\w*|fabricat\w*|bogus|cheat\w*|scam\w*)\b",
    re.I,
)


class LLMError(Exception):
    """Any problem calling or using the model; the message is safe to show in the UI."""


class InvalidAIOutput(LLMError):
    """The model replied, but not in a usable form."""


def get_model() -> str:
    return os.getenv("GROQ_MODEL", DEFAULT_MODEL)


def make_client(api_key: str) -> Groq:
    return Groq(api_key=api_key, timeout=30.0, max_retries=1)


def load_prompt(name: str) -> tuple[str, str]:
    """Return (system, user_template) from prompts/<name>.txt (split on ---USER---)."""
    text = (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8")
    system, _, user = text.partition("---USER---")
    return system.strip(), user.strip()


def _fill(template: str, values: dict) -> str:
    for k, v in values.items():
        template = template.replace("{{" + k + "}}", str(v))
    return template


def is_safe_text(text: str) -> bool:
    return not (_DECISION.search(text) or _ACCUSATION.search(text))


def _chat(client, system: str, user: str) -> str:
    try:
        resp = client.chat.completions.create(
            model=get_model(),
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.2,
            max_tokens=500,
            response_format={"type": "json_object"},
        )
    except groq.AuthenticationError:
        raise LLMError("The Groq API key was rejected. Check GROQ_API_KEY in your secrets / .env file.")
    except groq.RateLimitError:
        raise LLMError("Groq rate limit reached. Please wait a minute and try again.")
    except groq.APITimeoutError:
        raise LLMError("The Groq API timed out. Please try again.")
    except groq.APIConnectionError:
        raise LLMError("Could not reach the Groq API. Check your internet connection and try again.")
    except groq.APIStatusError as e:
        raise LLMError(f"The Groq API returned an error (status {getattr(e, 'status_code', '?')}). Please try again.")
    except Exception as e:  # noqa: BLE001 - never let a raw traceback reach the UI
        raise LLMError(f"Unexpected error while calling the AI service ({type(e).__name__}).")
    try:
        content = resp.choices[0].message.content
    except (AttributeError, IndexError, TypeError):
        raise InvalidAIOutput("The AI service returned an empty response.")
    if not content or not str(content).strip():
        raise InvalidAIOutput("The AI service returned an empty response.")
    return str(content)


def parse_json(text: str) -> dict:
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        raise InvalidAIOutput("The AI reply was not valid JSON. Please try again.")
    try:
        data = json.loads(t[start:end + 1])
    except json.JSONDecodeError:
        raise InvalidAIOutput("The AI reply was not valid JSON. Please try again.")
    if not isinstance(data, dict):
        raise InvalidAIOutput("The AI reply was not in the expected format.")
    return data


def _clean_desc(description: str) -> str:
    return redact(description)[:MAX_DESCRIPTION_CHARS]


# ---------------------------------------------------------------- summary
def summarise(client, policy_type: str, description: str) -> list[str]:
    """Two-line summary of the (redacted) description."""
    if not str(description or "").strip():
        raise LLMError("There is no description to summarise.")
    system, user = load_prompt("summary")
    user = _fill(user, {"policy_type": policy_type, "description": _clean_desc(description)})
    data = parse_json(_chat(client, system, user))
    lines = [data.get("line_1"), data.get("line_2")]
    if not all(isinstance(x, str) and x.strip() for x in lines):
        raise InvalidAIOutput("The AI summary was incomplete. Please try again.")
    lines = [x.strip() for x in lines]
    if not all(is_safe_text(x) for x in lines):
        raise InvalidAIOutput("The AI summary contained wording that is not allowed (decision or accusation terms) and was blocked.")
    return lines


# ---------------------------------------------------------- inconsistencies
def check_inconsistencies_raw(client, policy_type, incident_date, filed_date, gap_days,
                              description, prompt_name: str = "inconsistency") -> list:
    """Parsed-but-unfiltered questions (used by the live prompt tests)."""
    system, user = load_prompt(prompt_name)
    user = _fill(user, {
        "policy_type": policy_type, "incident_date": incident_date, "filed_date": filed_date,
        "gap_days": "unknown" if gap_days is None else gap_days,
        "description": _clean_desc(description),
    })
    data = parse_json(_chat(client, system, user))
    qs = data.get("questions")
    if not isinstance(qs, list):
        raise InvalidAIOutput("The AI reply did not contain a list of questions.")
    return qs


def filter_questions(qs: list) -> list[str]:
    """Keep only polite, neutral questions (end with '?', no accusation/decision wording)."""
    keep = []
    for q in qs:
        if isinstance(q, str) and q.strip().endswith("?") and is_safe_text(q):
            keep.append(q.strip())
    return keep[:3]


def check_inconsistencies(client, policy_type, incident_date, filed_date, gap_days,
                          description, prompt_name: str = "inconsistency") -> list[str]:
    if not str(description or "").strip():
        return []
    return filter_questions(check_inconsistencies_raw(
        client, policy_type, incident_date, filed_date, gap_days, description, prompt_name))


# ------------------------------------------------------------ request message
def fallback_request(policy_type: str, missing_docs: list[str]) -> dict:
    """Deterministic, safe template used when the AI draft is unavailable or fails validation."""
    bullets = "\n".join(f"- {d}" for d in missing_docs)
    body = (
        "Dear Claimant,\n\n"
        "Thank you for submitting your claim. To continue processing it, we kindly request "
        "you to share the following document(s):\n\n"
        f"{bullets}\n\n"
        "You may reply to this message with scanned copies or clear photographs. "
        "Please contact us if you have any questions.\n\n"
        "Warm regards,\nClaims Team"
    )
    return {"subject": "Request for additional documents", "body": body,
            "source": "template", "note": ""}


def _validate_request(subject, body, missing_docs: list[str]) -> str | None:
    """Return a reason string if the AI draft must be rejected, else None."""
    if not isinstance(subject, str) or not isinstance(body, str) or not subject.strip() or not body.strip():
        return "the AI draft was incomplete"
    text = f"{subject}\n{body}"
    norm = checker._norm(text)
    for d in missing_docs:
        if checker._norm(d) not in norm:
            return f"the AI draft left out the required document '{d}'"
    asked = {checker._norm(d) for d in missing_docs}
    for d in checker.ALL_DOCUMENTS:
        if checker._norm(d) not in asked and checker._norm(d) in norm:
            return f"the AI draft requested '{d}', which is not on the rules-table list"
    if not is_safe_text(text):
        return "the AI draft contained decision or accusation wording"
    return None


def draft_request(client, policy_type: str, missing_docs: list[str]) -> dict:
    """Polite request for the missing documents (list comes from the rules table, not the AI)."""
    if not missing_docs:
        raise LLMError("This claim has no missing documents, so there is nothing to request.")
    system, user = load_prompt("request")
    user = _fill(user, {"policy_type": policy_type,
                        "missing_docs": "\n".join(f"- {d}" for d in missing_docs)})
    data = parse_json(_chat(client, system, user))
    reason = _validate_request(data.get("subject"), data.get("body"), missing_docs)
    if reason:
        out = fallback_request(policy_type, missing_docs)
        out["note"] = f"Standard template used because {reason}."
        return out
    return {"subject": data["subject"].strip(), "body": data["body"].strip(),
            "source": "AI", "note": ""}
