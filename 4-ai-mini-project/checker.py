"""Rule-based completeness checks for insurance claims (no AI needed)."""
import json
from pathlib import Path

import pandas as pd

REQUIRED_FIELDS = [
    "claim_id", "claimant_name", "policy_number",
    "claim_type", "incident_date", "claim_amount", "description",
]

REQUIRED_DOCS = {
    "Health": ["claim_form", "id_proof", "hospital_bill", "discharge_summary"],
    "Motor": ["claim_form", "id_proof", "rc_book", "driving_license", "repair_estimate"],
    "Home": ["claim_form", "id_proof", "damage_photos", "repair_estimate"],
    "Life": ["claim_form", "id_proof", "death_certificate", "nominee_proof"],
}


def load_claims(source) -> pd.DataFrame:
    """Load claims from a strict-JSON file path, file-like object or list."""
    if isinstance(source, (str, Path)):
        with open(source, encoding="utf-8") as f:
            data = json.load(f)
    elif hasattr(source, "read"):
        data = json.load(source)
    else:
        data = source
    if isinstance(data, dict):
        data = data.get("claims", [data])
    return pd.DataFrame(data)


def _blank(value) -> bool:
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() == ""


def check_claim(claim) -> dict:
    """Return completeness result for one claim (dict or Series)."""
    claim = dict(claim)
    missing_fields = [f for f in REQUIRED_FIELDS if _blank(claim.get(f))]

    claim_type = str(claim.get("claim_type", "")).strip().title()
    required = REQUIRED_DOCS.get(claim_type, ["claim_form", "id_proof"])
    docs = claim.get("documents") or []
    if isinstance(docs, str):
        docs = [d.strip() for d in docs.split(",") if d.strip()]
    have = {str(d).strip().lower() for d in docs}
    missing_docs = [d for d in required if d not in have]

    total = len(REQUIRED_FIELDS) + len(required)
    score = round(100 * (total - len(missing_fields) - len(missing_docs)) / total)
    status = "Complete" if not missing_fields and not missing_docs else "Incomplete"
    return {
        "claim_id": claim.get("claim_id", ""),
        "claim_type": claim_type,
        "missing_fields": missing_fields,
        "missing_documents": missing_docs,
        "completeness_score": score,
        "status": status,
    }


def check_all(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([check_claim(r) for _, r in df.iterrows()])
