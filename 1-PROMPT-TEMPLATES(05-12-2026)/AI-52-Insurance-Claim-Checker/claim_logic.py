"""Rule-based logic for the Insurance Claim Completeness Checker (AI-52).

Everything that decides *completeness* lives here and is plain Python / pandas:
  - required documents come from RULES_TABLE (never from the LLM)
  - counts / filters are computed with pandas (never by the LLM)
  - names, policy numbers, phone numbers and vehicle numbers are removed before any API call
  - AI output is validated; unsafe or invalid output is rejected

The app NEVER approves or rejects a claim. It only reports completeness and flags items for a human.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any

import pandas as pd

REQUIRED_COLUMNS = ["claim_id", "policy_type", "claim_amount", "incident_date", "filed_date", "documents", "description"]

# --------------------------------------------------------------------------------------
# RULES TABLE: required documents per policy type (single source of truth)
# --------------------------------------------------------------------------------------
RULES_TABLE: dict[str, list[str]] = {
    "Motor": ["Claim Form", "Policy Copy", "RC Book", "Driving License", "FIR", "Damage Photos", "Repair Estimate"],
    "Health": ["Claim Form", "Policy Copy", "ID Proof", "Doctor Prescription", "Hospital Bills", "Discharge Summary"],
    "Home": ["Claim Form", "Policy Copy", "Ownership Proof", "FIR", "Damage Photos", "Repair Estimate"],
}

# Spelling / wording variants -> canonical document name (keys are lower-case)
DOC_ALIASES: dict[str, str] = {
    "claim form": "Claim Form",
    "policy copy": "Policy Copy", "policy": "Policy Copy",
    "rc book": "RC Book", "rc": "RC Book",
    "driving license": "Driving License", "driving licence": "Driving License",
    "fir": "FIR", "police report": "FIR",
    "damage photos": "Damage Photos", "damage photo": "Damage Photos", "photos": "Damage Photos",
    "repair estimate": "Repair Estimate", "repair quotation": "Repair Estimate",
    "id proof": "ID Proof",
    "doctor prescription": "Doctor Prescription",
    "hospital bills": "Hospital Bills",
    "discharge summary": "Discharge Summary",
    "ownership proof": "Ownership Proof",
}

ALL_CANONICAL_DOCS = sorted({d for docs in RULES_TABLE.values() for d in docs})

LATE_FILING_DAYS = 90
STATUS_COMPLETE, STATUS_INCOMPLETE, STATUS_ATTENTION = "Complete", "Incomplete", "Needs Attention"

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}


# --------------------------------------------------------------------------------------
# Loading + validation
# --------------------------------------------------------------------------------------
class DataError(ValueError):
    """Raised with a user-friendly message when the uploaded file is unusable."""


def load_claims(file_or_path: Any, filename: str = "") -> pd.DataFrame:
    """Read a CSV or JSON claims file into a DataFrame and validate the columns."""
    name = (filename or str(file_or_path)).lower()
    try:
        if name.endswith(".json"):
            if hasattr(file_or_path, "read"):
                data = json.loads(_read_text(file_or_path))
            else:
                with open(file_or_path, encoding="utf-8") as f:
                    data = json.load(f)
            if not isinstance(data, list):
                raise DataError("The JSON file must contain a list of claim objects, e.g. [ {...}, {...} ].")
            df = pd.DataFrame(data)
        elif name.endswith(".csv"):
            df = pd.read_csv(file_or_path)
        else:
            raise DataError("Unsupported file type. Please upload a .csv or .json file.")
    except DataError:
        raise
    except pd.errors.EmptyDataError:
        raise DataError("The uploaded file is empty.")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DataError(f"The file could not be read ({exc}). Please check the format.")
    except Exception as exc:  # noqa: BLE001 - show a clear message instead of a stack trace
        raise DataError(f"The file could not be read: {exc}")
    return validate_columns(df)


def _read_text(f: Any) -> str:
    if hasattr(f, "seek"):
        f.seek(0)
    raw = f.read()
    return raw.decode("utf-8") if isinstance(raw, bytes) else raw


def validate_columns(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        raise DataError("The uploaded file has no rows. Please upload a file with claim records.")
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataError(
            "This does not look like a claims file. Missing required column(s): "
            + ", ".join(missing) + ". Expected: " + ", ".join(REQUIRED_COLUMNS) + "."
        )
    return df[REQUIRED_COLUMNS]


# --------------------------------------------------------------------------------------
# Document rules
# --------------------------------------------------------------------------------------
def parse_documents(raw: Any) -> tuple[set[str], list[str]]:
    """Split a semicolon-separated string -> (canonical docs found, unrecognised items)."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)) or not str(raw).strip():
        return set(), []
    found: set[str] = set()
    unknown: list[str] = []
    for item in str(raw).split(";"):
        key = re.sub(r"\s+", " ", item.strip().lower())
        if not key:
            continue
        if key in DOC_ALIASES:
            found.add(DOC_ALIASES[key])
        else:
            unknown.append(item.strip())
    return found, unknown


def missing_documents(policy_type: Any, documents: Any) -> list[str] | None:
    """Return missing documents from the rules table (None if policy type has no rules)."""
    ptype = str(policy_type).strip().title() if policy_type is not None else ""
    if ptype not in RULES_TABLE:
        return None
    found, _ = parse_documents(documents)
    return [d for d in RULES_TABLE[ptype] if d not in found]


# --------------------------------------------------------------------------------------
# Date consistency (deterministic facts; the LLM only phrases them as questions)
# --------------------------------------------------------------------------------------
_NUMERIC_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_TEXT_DATE = re.compile(r"\b(\d{1,2})\s+(" + "|".join(m.capitalize() for m in MONTHS) + r")\s+(\d{4})\b", re.I)


def extract_description_dates(text: Any) -> list[date]:
    """Dates written inside the description (dd/mm/yyyy or '22 May 2026')."""
    if not isinstance(text, str):
        return []
    out: list[date] = []
    for d, m, y in _NUMERIC_DATE.findall(text):
        try:
            out.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for d, mon, y in _TEXT_DATE.findall(text):
        try:
            out.append(date(int(y), MONTHS[mon.lower()], int(d)))
        except ValueError:
            pass
    return out


def date_flags(description: Any, incident: pd.Timestamp, filed: pd.Timestamp) -> list[str]:
    """Factual observations about the dates, worded neutrally. For human review only."""
    flags: list[str] = []
    if pd.isna(incident) or pd.isna(filed):
        return flags
    gap = (filed - incident).days
    text = description.lower() if isinstance(description, str) else ""
    for d in extract_description_dates(description):
        if d != incident.date():
            flags.append(f"Description mentions {d.isoformat()} but the incident date field is {incident.date().isoformat()}.")
            break
    if re.search(r"\b(yesterday|last night|this morning|today|immediately)\b", text) and gap > 3:
        flags.append(f"Description suggests the incident was very recent, but the claim was filed {gap} days after the incident date.")
    if "a few days ago" in text and gap > 21:
        flags.append(f"Description says 'a few days ago', but the claim was filed {gap} days after the incident date.")
    if "last month" in text and incident.to_period("M") == filed.to_period("M"):
        flags.append("Description says 'last month', but the incident date and filed date fall in the same month.")
    if gap > LATE_FILING_DAYS:
        flags.append(f"Claim was filed {gap} days after the incident date.")
    return flags


# --------------------------------------------------------------------------------------
# Evaluate every claim (pandas)
# --------------------------------------------------------------------------------------
def evaluate_claims(df: pd.DataFrame, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    df = df.copy().reset_index(drop=True)
    df["claim_id"] = df["claim_id"].astype(str).str.strip()
    df["claim_amount"] = pd.to_numeric(df["claim_amount"], errors="coerce")
    df["incident_dt"] = pd.to_datetime(df["incident_date"], errors="coerce")
    df["filed_dt"] = pd.to_datetime(df["filed_date"], errors="coerce")
    df["days_to_file"] = (df["filed_dt"] - df["incident_dt"]).dt.days
    dup = df["claim_id"].duplicated(keep=False)

    rows = []
    for i, r in df.iterrows():
        attention: list[str] = []
        missing = missing_documents(r["policy_type"], r["documents"])
        if missing is None:
            attention.append(f"Policy type '{r['policy_type']}' is not in the rules table, so required documents cannot be checked.")
        if dup.iloc[i]:
            attention.append("Duplicate claim_id appears more than once in the file.")
        if pd.isna(r["claim_amount"]) or r["claim_amount"] <= 0:
            attention.append("Claim amount is missing or not greater than zero.")
        if not isinstance(r["description"], str) or not r["description"].strip():
            attention.append("Description is missing.")
        if pd.isna(r["incident_dt"]) or pd.isna(r["filed_dt"]):
            attention.append("Incident date or filed date is missing or invalid.")
        else:
            if r["filed_dt"] < r["incident_dt"]:
                attention.append("Filed date is before the incident date.")
            if r["filed_dt"].date() > today:
                attention.append("Filed date is in the future.")
            if r["incident_dt"].date() > today:
                attention.append("Incident date is in the future.")
        flags = date_flags(r["description"], r["incident_dt"], r["filed_dt"])
        _, unknown_docs = parse_documents(r["documents"])
        if unknown_docs:
            flags.append("Unrecognised document name(s): " + ", ".join(unknown_docs) + ".")

        if attention:
            status = STATUS_ATTENTION
        elif missing:
            status = STATUS_INCOMPLETE
        else:
            status = STATUS_COMPLETE
        rows.append({
            "status": status,
            "missing_documents": missing if missing is not None else [],
            "attention_reasons": attention,
            "review_flags": flags,
        })
    out = pd.concat([df, pd.DataFrame(rows)], axis=1)
    out["missing_count"] = out["missing_documents"].apply(len)
    return out


def summary_counts(res: pd.DataFrame) -> dict[str, int]:
    """All totals are computed with pandas."""
    vc = res["status"].value_counts()
    return {
        "total": int(len(res)),
        "complete": int(vc.get(STATUS_COMPLETE, 0)),
        "incomplete": int(vc.get(STATUS_INCOMPLETE, 0)),
        "attention": int(vc.get(STATUS_ATTENTION, 0)),
        "with_review_flags": int((res["review_flags"].apply(len) > 0).sum()),
    }


def display_table(res: pd.DataFrame) -> pd.DataFrame:
    t = res[["claim_id", "policy_type", "claim_amount", "incident_date", "filed_date", "days_to_file", "status"]].copy()
    t["missing_documents"] = res["missing_documents"].apply("; ".join)
    t["attention_reasons"] = res["attention_reasons"].apply(" | ".join)
    t["review_flags"] = res["review_flags"].apply(" | ".join)
    return t


# --------------------------------------------------------------------------------------
# Privacy: redact before ANY API call
# --------------------------------------------------------------------------------------
_REDACTIONS = [
    (re.compile(r"\b(?i:my name is) [A-Z][\w'-]*(?: [A-Z][\w'-]*)*"), "My name is [NAME REMOVED]"),
    (re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr|Shri|Smt)\.?\s+[A-Z][\w'-]*(?:\s+[A-Z][\w'-]*)?"), "[NAME REMOVED]"),
    (re.compile(r"\bPOL-\d{4}-\d+\b", re.I), "[POLICY NUMBER REMOVED]"),
    (re.compile(r"\b[A-Z]{2}\s?\d{2}\s?[A-Z]{1,3}\s?\d{4}\b"), "[VEHICLE NUMBER REMOVED]"),
    (re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"), "[PHONE REMOVED]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL REMOVED]"),
]


def redact(text: Any) -> str:
    if not isinstance(text, str):
        return ""
    for pattern, repl in _REDACTIONS:
        text = pattern.sub(repl, text)
    return text


# --------------------------------------------------------------------------------------
# AI payload, fallback template, output validation
# --------------------------------------------------------------------------------------
def build_ai_payload(row: pd.Series) -> dict[str, Any]:
    """Only the fields the prompt needs. No claim_id, amount, names or policy numbers."""
    return {
        "policy_type": str(row["policy_type"]),
        "incident_date": str(row["incident_date"]),
        "filed_date": str(row["filed_date"]),
        "description": redact(row["description"]),
        "missing_documents": list(row["missing_documents"]),
        "date_observations": list(row["review_flags"]),
    }


def template_message(missing: list[str]) -> str:
    """Rule-based polite request, used when AI is unavailable or its output is rejected."""
    if not missing:
        return ""
    items = "\n".join(f"  {i}. {d}" for i, d in enumerate(missing, 1))
    return (
        "Dear Claimant,\n\n"
        "Thank you for submitting your claim. To help our team continue with the next step of the "
        "review, could you please share the following document(s) when convenient?\n\n"
        f"{items}\n\n"
        "If you have already sent any of these, please let us know and we will be glad to check. "
        "Please feel free to contact us if you need any help.\n\n"
        "Warm regards,\nClaims Support Team"
    )


_DECISION_WORDS = re.compile(
    r"\b(approv\w*|reject\w*|den(?:y|ied|ial)|declin\w*|fraud\w*|suspicious|liar|lying|dishonest|fake|false claim|"
    r"will be paid|payout|settle(?:d|ment)?|eligible|ineligible|not covered|cover(?:ed)? under)\b", re.I)
_ACCUSATION_WORDS = re.compile(r"\b(fraud\w*|suspicious|lie[sd]?|lying|liar|dishonest|fake|false|misleading|inconsistent claim)\b", re.I)


class AIOutputError(ValueError):
    pass


def parse_ai_json(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIOutputError(f"AI did not return valid JSON ({exc.msg}).")
    if not isinstance(data, dict):
        raise AIOutputError("AI output was not a JSON object.")
    return data


def validate_ai_output(data: dict[str, Any], missing: list[str]) -> dict[str, Any]:
    """Check keys, types, tone and the human-in-the-loop boundary. Raises AIOutputError if unsafe/invalid."""
    for key in ("summary", "inconsistency_questions", "request_message"):
        if key not in data:
            raise AIOutputError(f"AI output is missing '{key}'.")
    summary, questions, message = data["summary"], data["inconsistency_questions"], data["request_message"]
    if not isinstance(summary, str) or not summary.strip():
        raise AIOutputError("Summary is empty.")
    if not isinstance(questions, list) or not all(isinstance(q, str) for q in questions):
        raise AIOutputError("inconsistency_questions must be a list of strings.")
    if not isinstance(message, str):
        raise AIOutputError("request_message must be text.")

    lines = [ln for ln in summary.strip().splitlines() if ln.strip()]
    if len(lines) > 2:
        raise AIOutputError("Summary is longer than 2 lines.")
    for q in questions:
        if not q.strip().endswith("?"):
            raise AIOutputError("An inconsistency was not phrased as a question.")
        if _ACCUSATION_WORDS.search(q):
            raise AIOutputError("An inconsistency question used accusatory wording.")
    for label, txt in (("summary", summary), ("request message", message), *[("question", q) for q in questions]):
        if _DECISION_WORDS.search(txt):
            raise AIOutputError(f"The {label} contained decision/approval language, which is not allowed.")

    if not missing:
        message = ""  # nothing to request - never let the model invent a request
    else:
        low = message.lower()
        absent = [d for d in missing if d.lower() not in low]
        if absent:
            raise AIOutputError("Request message does not mention: " + ", ".join(absent) + ".")
        extra = [d for d in ALL_CANONICAL_DOCS if d not in missing and d.lower() in low]
        if extra:
            raise AIOutputError("Request message asks for document(s) that are not missing: " + ", ".join(extra) + ".")
        if re.search(r"\[[A-Z ]*REMOVED\]|\[NAME\]", message):
            raise AIOutputError("Request message contains a redaction placeholder.")
    return {"summary": summary.strip(), "inconsistency_questions": [q.strip() for q in questions], "request_message": message.strip()}
