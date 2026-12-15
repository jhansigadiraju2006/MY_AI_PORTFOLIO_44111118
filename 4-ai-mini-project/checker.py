"""Rule-based claim completeness checks.

NO AI is used in this module. Missing documents come only from RULES_DF,
and every count / total / filter is computed with pandas.
The module never approves or rejects a claim: it reports status and flags.
"""
from __future__ import annotations

import re

import pandas as pd

REQUIRED_COLUMNS = [
    "claim_id", "policy_type", "claim_amount",
    "incident_date", "filed_date", "documents", "description",
]
POLICY_TYPES = ["Motor", "Health", "Home"]
LATE_FILING_DAYS = 90  # filing later than this is flagged for a human to look at

# --------------------------------------------------------------------------
# Rules table: (policy_type, required_document, min_claim_amount)
# min_claim_amount = 0 means "always required"; otherwise the document is
# required only when the claimed amount is at least that value (INR).
# --------------------------------------------------------------------------
_RULES = [
    ("Motor", "Claim Form", 0),
    ("Motor", "Driving License", 0),
    ("Motor", "RC Copy", 0),
    ("Motor", "Repair Estimate", 0),
    ("Motor", "Damage Photos", 0),
    ("Motor", "FIR / Police Report", 50000),
    ("Health", "Claim Form", 0),
    ("Health", "Hospital Bill", 0),
    ("Health", "Discharge Summary", 0),
    ("Health", "Doctor Prescription", 0),
    ("Health", "ID Proof", 0),
    ("Health", "Diagnostic Reports", 50000),
    ("Home", "Claim Form", 0),
    ("Home", "Property Documents", 0),
    ("Home", "Damage Photos", 0),
    ("Home", "Repair Estimate", 0),
    ("Home", "ID Proof", 0),
    ("Home", "FIR / Police Report", 100000),
]
RULES_DF = pd.DataFrame(
    _RULES, columns=["policy_type", "required_document", "min_claim_amount"]
)


def rules_for_display() -> pd.DataFrame:
    out = RULES_DF.copy()
    out["required_when"] = out["min_claim_amount"].map(
        lambda x: "Always" if x == 0 else f"Claim amount >= INR {x:,}"
    )
    return out[["policy_type", "required_document", "required_when"]]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


# Common spellings -> canonical document name from the rules table.
_ALIASES = {
    "dl": "Driving License", "driving licence": "Driving License",
    "rc": "RC Copy", "rc book": "RC Copy", "registration certificate": "RC Copy",
    "estimate": "Repair Estimate", "repair quotation": "Repair Estimate",
    "photos": "Damage Photos", "photographs": "Damage Photos",
    "damage photographs": "Damage Photos", "damage photo": "Damage Photos",
    "fir": "FIR / Police Report", "police report": "FIR / Police Report",
    "fir copy": "FIR / Police Report",
    "hospital bills": "Hospital Bill", "hospital invoice": "Hospital Bill",
    "final bill": "Hospital Bill",
    "discharge report": "Discharge Summary",
    "prescription": "Doctor Prescription", "prescriptions": "Doctor Prescription",
    "diagnostic report": "Diagnostic Reports", "lab reports": "Diagnostic Reports",
    "test reports": "Diagnostic Reports",
    "id": "ID Proof", "aadhaar": "ID Proof", "aadhar": "ID Proof",
    "aadhaar card": "ID Proof", "pan card": "ID Proof", "voter id": "ID Proof",
    "property papers": "Property Documents", "title deed": "Property Documents",
    "sale deed": "Property Documents",
}
ALL_DOCUMENTS = list(dict.fromkeys(RULES_DF["required_document"]))
_DOC_LOOKUP = {_norm(d): d for d in ALL_DOCUMENTS}
_DOC_LOOKUP.update({_norm(k): v for k, v in _ALIASES.items()})


def parse_documents(documents: str) -> tuple[set[str], list[str]]:
    """Split the semicolon-separated cell into (recognised canonical names, unrecognised raw names)."""
    recognised: set[str] = set()
    unrecognised: list[str] = []
    for part in str(documents or "").split(";"):
        part = part.strip()
        if not part:
            continue
        canon = _DOC_LOOKUP.get(_norm(part))
        if canon:
            recognised.add(canon)
        else:
            unrecognised.append(part)
    return recognised, unrecognised


def normalise_policy_type(value: str) -> str | None:
    v = str(value or "").strip().title()
    return v if v in POLICY_TYPES else None


def required_documents(policy_type: str | None, amount: float | None) -> list[str]:
    """Documents required for this policy type and amount, straight from the rules table."""
    if policy_type is None:
        return []
    amt = 0.0 if amount is None or pd.isna(amount) else float(amount)
    mask = (RULES_DF["policy_type"] == policy_type) & (RULES_DF["min_claim_amount"] <= amt)
    return RULES_DF.loc[mask, "required_document"].tolist()


def _to_amount(value) -> float:
    cleaned = re.sub(r"[^\d.\-]", "", str(value or ""))
    try:
        return float(cleaned)
    except ValueError:
        return float("nan")


def _to_date(value):
    s = str(value or "").strip()
    if not s:
        return pd.NaT
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", s):  # ISO first, so dayfirst cannot swap month/day
        return pd.to_datetime(s, errors="coerce", format="%Y-%m-%d")
    return pd.to_datetime(s, errors="coerce", dayfirst=True, format="mixed")  # e.g. 18/04/2026


def check_claim(policy_type, amount, incident_date, filed_date, documents,
                description, today: pd.Timestamp, duplicate: bool = False,
                claim_id: str = "x") -> dict:
    """Check ONE claim. Returns status, missing documents and flags (all rule-based)."""
    flags: list[str] = []
    ptype = normalise_policy_type(policy_type)
    amt = _to_amount(amount)
    inc, fil = _to_date(incident_date), _to_date(filed_date)

    if not str(claim_id or "").strip():
        flags.append("Missing claim_id")
    if duplicate:
        flags.append("Duplicate claim_id in file")
    if ptype is None:
        flags.append(f"Unknown policy type '{str(policy_type).strip()}' (expected Motor / Health / Home)")
    if pd.isna(amt) or amt <= 0:
        flags.append("Claim amount is missing, zero or not a number")
    if pd.isna(inc):
        flags.append("Incident date is missing or not a valid date")
    if pd.isna(fil):
        flags.append("Filed date is missing or not a valid date")
    gap = None
    if not pd.isna(inc) and not pd.isna(fil):
        gap = int((fil - inc).days)
        if gap < 0:
            flags.append(f"Filed date is {abs(gap)} day(s) before the incident date")
        elif gap > LATE_FILING_DAYS:
            flags.append(f"Filed {gap} days after the incident (more than {LATE_FILING_DAYS})")
    if not pd.isna(inc) and inc > today:
        flags.append("Incident date is in the future")
    if not pd.isna(fil) and fil > today:
        flags.append("Filed date is in the future")
    if not str(description or "").strip():
        flags.append("Description is empty")

    submitted, unrecognised = parse_documents(documents)
    required = required_documents(ptype, amt)
    missing = [d for d in required if d not in submitted]

    if flags:
        status = "Needs Attention"
    elif missing:
        status = "Incomplete"
    else:
        status = "Complete"

    iso = lambda ts, raw: raw if pd.isna(ts) else ts.strftime("%Y-%m-%d")
    return {
        "policy_type": ptype or str(policy_type).strip(),
        "claim_amount": amt,
        "incident_date": iso(inc, str(incident_date).strip()),
        "filed_date": iso(fil, str(filed_date).strip()),
        "days_to_file": gap,
        "status": status,
        "missing_list": missing,
        "missing_documents": "; ".join(missing),
        "missing_count": len(missing),
        "flags": "; ".join(flags),
        "unrecognised_documents": "; ".join(unrecognised),
    }


def evaluate_claims(df: pd.DataFrame, today=None) -> pd.DataFrame:
    """Run the rules over every claim and return a results table."""
    today = pd.Timestamp(today).normalize() if today is not None else pd.Timestamp.today().normalize()
    df = df.reset_index(drop=True)
    ids = df["claim_id"].astype(str).str.strip()
    dup = ids.ne("") & ids.duplicated(keep=False)

    records = []
    for i, row in enumerate(df.itertuples(index=False)):
        res = check_claim(
            row.policy_type, row.claim_amount, row.incident_date, row.filed_date,
            row.documents, row.description, today,
            duplicate=bool(dup.iloc[i]), claim_id=row.claim_id,
        )
        res.update({"claim_id": ids.iloc[i], "documents": row.documents,
                    "description": row.description})
        records.append(res)

    out = pd.DataFrame(records)
    out["days_to_file"] = pd.array(out["days_to_file"].tolist(), dtype="Int64")
    cols = ["claim_id", "policy_type", "claim_amount", "incident_date", "filed_date",
            "days_to_file", "status", "missing_documents", "missing_count", "flags",
            "unrecognised_documents", "documents", "description", "missing_list"]
    return out[cols]


def summary_metrics(results: pd.DataFrame) -> dict:
    """All headline numbers are computed here with pandas (never by the LLM)."""
    counts = results["status"].value_counts()
    amt = results["claim_amount"]
    return {
        "total": int(len(results)),
        "complete": int(counts.get("Complete", 0)),
        "incomplete": int(counts.get("Incomplete", 0)),
        "needs_attention": int(counts.get("Needs Attention", 0)),
        "total_amount": float(amt.sum()),
        "average_amount": float(amt.mean()) if amt.notna().any() else 0.0,
    }


def missing_document_frequency(results: pd.DataFrame) -> pd.Series:
    return results["missing_list"].explode().dropna().value_counts()


class ClaimsFileError(Exception):
    """Raised with a user-friendly message when the uploaded file is unusable."""


def load_claims(source) -> pd.DataFrame:
    """Read and validate a claims CSV (path or file-like object)."""
    try:
        df = pd.read_csv(source, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise ClaimsFileError("The file is empty. Please upload a CSV with a header row and claim rows.")
    except (pd.errors.ParserError, UnicodeDecodeError):
        raise ClaimsFileError("This file could not be read as a CSV. Please upload a plain-text .csv file.")
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ClaimsFileError(
            "Wrong file: missing required column(s): " + ", ".join(missing)
            + ". Expected columns: " + ", ".join(REQUIRED_COLUMNS) + "."
        )
    df = df[REQUIRED_COLUMNS].apply(lambda c: c.str.strip())
    df = df[(df != "").any(axis=1)].reset_index(drop=True)
    if df.empty:
        raise ClaimsFileError("The file has the right columns but no claim rows.")
    return df
