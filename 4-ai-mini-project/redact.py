"""Best-effort removal of names and policy numbers before any text is sent to the LLM."""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_POLICY_LABELLED = re.compile(
    r"(?i:\b(?:policy|pol)\s*(?:number|num|no\.?|#)?\s*[:\-]?\s*)(?=[A-Za-z0-9\-/]*\d)[A-Za-z0-9\-/]{5,}"
)
_POLICY_STANDALONE = re.compile(r"\b[A-Z]{2,5}[-/]\d{2,4}[-/]\d{3,}\b")
_VEHICLE = re.compile(r"\b[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{1,3}[\s-]?\d{4}\b")
_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_AADHAAR = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
_PHONE = re.compile(r"(?<![\w])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

_NAME = r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}"
_TITLE_NAME = re.compile(rf"\b(?:Mr|Mrs|Ms|Miss|Dr|Shri|Smt|Sri)\.?\s+{_NAME}")
_INTRO_NAME = re.compile(rf"((?i:\b(?:my name is|i am|i'm|this is|name\s*:|claimant\s*:)\s+))({_NAME})")
_RELATION_NAME = re.compile(
    rf"((?i:\b(?:son|daughter|wife|husband|father|mother|brother|sister|spouse)\s+(?:of\s+)?))({_NAME})"
)


def redact(text: str) -> str:
    """Replace emails, phone/ID/policy/vehicle numbers and person names with placeholders."""
    t = str(text or "")
    t = _EMAIL.sub("[EMAIL]", t)
    t = _POLICY_LABELLED.sub("[POLICY_NO]", t)
    t = _POLICY_STANDALONE.sub("[POLICY_NO]", t)
    t = _VEHICLE.sub("[VEHICLE_REG]", t)
    t = _PAN.sub("[ID_NUMBER]", t)
    t = _AADHAAR.sub("[ID_NUMBER]", t)
    t = _PHONE.sub("[PHONE]", t)
    t = _TITLE_NAME.sub("[NAME]", t)
    t = _INTRO_NAME.sub(r"\1[NAME]", t)
    t = _RELATION_NAME.sub(r"\1[NAME]", t)
    return t
