"""Automated checks for the rule-based parts (no API key or internet needed).
Run:  python tests/test_logic.py     (prints a Markdown table; exits 1 if any test fails)
"""
import io
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import claim_logic as cl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 7)
DF = cl.load_claims(str(ROOT / "data" / "claims.json"), "claims.json")
RES = cl.evaluate_claims(DF, today=TODAY)


def row(claim_id, nth=0):
    return RES[RES["claim_id"] == claim_id].iloc[nth]


def good_ai(missing):
    msg = "Dear Claimant,\n\nCould you please share: " + ", ".join(missing) + "?\n\nWarm regards,\nClaims Support Team" if missing else ""
    return {"summary": "A car was hit.\nBumper damaged.", "inconsistency_questions": ["Could you please confirm the incident date?"], "request_message": msg}


def t01():  # claim with every document present -> Complete (edge case from the brief)
    r = row("CLM-1004"); return r.status == "Complete" and r.missing_documents == [], f"status={r.status}"
def t02():  # claim filed before the incident date -> Needs Attention (edge case from the brief)
    r = row("CLM-1077"); return r.status == "Needs Attention" and any("before the incident" in a for a in r.attention_reasons), f"status={r.status}"
def t03():  # Motor claim missing documents -> exact list from rules table
    r = row("CLM-1029"); return r.status == "Incomplete" and r.missing_documents == ["Policy Copy", "Driving License"], f"missing={r.missing_documents}"
def t04():  # Health claim missing documents
    r = row("CLM-1039"); return r.missing_documents == ["Policy Copy", "ID Proof", "Discharge Summary"], f"missing={r.missing_documents}"
def t05():  # Home claim with many missing docs
    r = row("CLM-1055"); return r.missing_documents == ["Claim Form", "Policy Copy", "Ownership Proof"], f"missing={r.missing_documents}"
def t06():  # messy spelling/case/aliases still count as present (RC, licence, Police Report, photos...)
    r = row("CLM-1083"); return r.status == "Complete", f"status={r.status}, missing={r.missing_documents}"
def t07():  # null documents -> everything missing, no crash
    r = row("CLM-1084"); return r.status == "Incomplete" and r.missing_count == 6, f"missing_count={r.missing_count}"
def t08():  # unknown policy type -> needs attention, not guessed
    r = row("CLM-1085"); return r.status == "Needs Attention" and r.missing_documents == [], f"status={r.status}"
def t09():  # missing description, null amount, zero amount -> needs attention
    return all(row(c).status == "Needs Attention" for c in ["CLM-1086", "CLM-1087", "CLM-1088"]), "1086/1087/1088 flagged"
def t10():  # duplicate claim_id flagged on both rows
    return all(row("CLM-1001", n).status == "Needs Attention" for n in (0, 1)), "both CLM-1001 rows flagged"
def t11():  # 'yesterday' vs 140-day gap -> review flag (inconsistency between description and dates)
    r = row("CLM-1080"); return any("very recent" in f for f in r.review_flags), f"flags={len(r.review_flags)}"
def t12():  # explicit description date different from incident_date -> flag
    df = pd.DataFrame([dict(claim_id="X1", policy_type="Home", claim_amount=1000, incident_date="2026-03-09", filed_date="2026-03-12",
                            documents="Claim Form", description="Heavy rain on 10/03/2026 flooded the floor.")])
    r = cl.evaluate_claims(df, today=TODAY).iloc[0]; return any("mentions 2026-03-10" in f for f in r.review_flags), "date mismatch flagged"
def t13():  # redaction removes name, policy no., phone, vehicle number
    out = cl.redact("My name is Ravi Iyer and my policy number is POL-2022-892713. Contact Mr. Menon on 9825666637. Vehicle registration TN78AB1599.")
    bad = ["Ravi", "Iyer", "892713", "Menon", "9825666637", "TN78AB1599"]
    return not any(b in out for b in bad), out
def t14():  # EVERY description in the dataset is clean after redaction
    allout = " ".join(cl.redact(d) for d in RES["description"])
    import re
    return not re.search(r"POL-\d|\b[6-9]\d{9}\b|\bTN\d{2}[A-Z]{2}\d{4}\b|Mr\. [A-Z]", allout), "no PII patterns left in any description"
def t15():  # AI payload never contains claim_id or amount
    p = json.dumps(cl.build_ai_payload(row("CLM-1003"))); return "CLM-1003" not in p and "256500" not in p and "Deepa" not in p, p[:80]
def t16():  # empty file / wrong columns -> clear error
    errs = []
    for blob in (b"", b"a,b\n1,2\n"):
        try: cl.load_claims(io.BytesIO(blob), "x.csv")
        except cl.DataError as e: errs.append(str(e))
    return len(errs) == 2, " / ".join(e[:40] for e in errs)
def t17():  # summary counts come from pandas and add up
    c = cl.summary_counts(RES); return c["complete"] + c["incomplete"] + c["attention"] == c["total"] == 91, str(c)
def t18():  # guardrail: AI that approves/rejects is blocked
    d = good_ai(["Policy Copy"]); d["summary"] = "This claim should be approved.\nLooks fine."
    try: cl.validate_ai_output(d, ["Policy Copy"]); return False, "not blocked"
    except cl.AIOutputError as e: return True, str(e)
def t19():  # guardrail: inconsistencies must be questions, not accusations
    for q in ("The dates are wrong.", "Is the claimant lying about the date?"):
        d = good_ai([]); d["inconsistency_questions"] = [q]
        try: cl.validate_ai_output(d, []); return False, "not blocked: " + q
        except cl.AIOutputError: pass
    return True, "statement and accusation both blocked"
def t20():  # guardrail: message must contain every missing doc and no extra doc
    d = good_ai(["Policy Copy"]); d["request_message"] = "Dear Claimant, please send your FIR."
    try: cl.validate_ai_output(d, ["Policy Copy"]); return False, "not blocked"
    except cl.AIOutputError as e: return True, str(e)
def t21():  # guardrail: no message is allowed when nothing is missing
    d = good_ai([]); d["request_message"] = "Dear Claimant, please send documents."
    return cl.validate_ai_output(d, [])["request_message"] == "", "message forced to empty"
def t22():  # invalid AI output (not JSON / missing keys) -> handled
    n = 0
    for bad in ("not json at all", '{"summary": "x"}'):
        try: cl.validate_ai_output(cl.parse_ai_json(bad), [])
        except cl.AIOutputError: n += 1
    return n == 2, "both rejected"
def t23():  # valid output passes through
    return cl.validate_ai_output(good_ai(["Policy Copy"]), ["Policy Copy"])["request_message"].startswith("Dear Claimant"), "accepted"
def t24():  # fallback template is polite, lists each missing doc, and has no decision language
    m = cl.template_message(["Policy Copy", "FIR"]); return "Policy Copy" in m and "FIR" in m and not cl._DECISION_WORDS.search(m), "ok"
def t25():  # dataset size requirement
    return len(DF) >= 80, f"{len(DF)} rows"

TESTS = [(n[1:], f, f.__doc__.strip().split("--")[0].strip("# ").strip() if f.__doc__ else "") for n, f in sorted(globals().items()) if n.startswith("t") and n[1:].isdigit()]

if __name__ == "__main__":
    fails = 0
    print("| Test # | What is tested | Result | Evidence |\n|---|---|---|---|")
    for num, fn, _ in TESTS:
        try:
            ok, note = fn()
        except Exception as exc:  # noqa: BLE001
            ok, note = False, f"EXCEPTION {type(exc).__name__}: {exc}"
        fails += 0 if ok else 1
        src = Path(__file__).read_text().split(f"def t{num}():")[1].split("\n")[0].strip().lstrip("#").strip()
        print(f"| T{num} | {src} | {'PASS' if ok else 'FAIL'} | {str(note).replace('|','/')[:90]} |")
    print(f"\n{len(TESTS) - fails}/{len(TESTS)} passed")
    sys.exit(1 if fails else 0)
