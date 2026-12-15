"""Offline test runner (no API key needed). Writes test-log.md with real pass/fail results.

Run:  python tests/run_tests.py
The AI layer is tested with a fake Groq client so the guards around AI output
(invalid JSON, accusatory wording, extra documents, API errors) are exercised.
"""
import io
import re
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import groq
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import checker  # noqa: E402
import llm  # noqa: E402
from redact import redact  # noqa: E402

TODAY = pd.Timestamp("2026-12-15")


def claim(ptype="Motor", amount=30000, inc="2026-05-01", fil="2026-05-05",
          docs="", desc="Car damaged in a collision.", **kw):
    return checker.check_claim(ptype, amount, inc, fil, docs, desc, TODAY, **kw)


def fake_client(content=None, exc=None):
    def create(**_):
        if exc:
            raise exc
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


MOTOR_BASE = "Claim Form; Driving License; RC Copy; Repair Estimate; Damage Photos"
HEALTH_ALL = ("Claim Form; Hospital Bill; Discharge Summary; Doctor Prescription; "
              "ID Proof; Diagnostic Reports")
TESTS = []


def test(tid, name, inp, expected):
    def deco(fn):
        TESTS.append((tid, name, inp, expected, fn))
        return fn
    return deco


@test("T01", "Complete Motor claim (amount < FIR threshold)", "Motor, INR 30,000, 5 base docs", "Status Complete, nothing missing")
def _():
    r = claim(docs=MOTOR_BASE)
    assert r["status"] == "Complete" and r["missing_list"] == [], r


@test("T02", "Motor claim missing Driving License", "Motor, INR 30,000, base docs minus DL", "Incomplete; missing == [Driving License]")
def _():
    r = claim(docs="Claim Form; RC Copy; Repair Estimate; Damage Photos")
    assert r["status"] == "Incomplete" and r["missing_list"] == ["Driving License"], r


@test("T03", "EDGE: claim filed before the incident date", "incident 2026-05-10, filed 2026-05-04, all docs", "Needs Attention, flag mentions filed-before-incident")
def _():
    r = claim(inc="2026-05-10", fil="2026-05-04", docs=MOTOR_BASE)
    assert r["status"] == "Needs Attention" and "before the incident" in r["flags"], r


@test("T04", "EDGE: claim with every document present (Health, INR 1.2 lakh)", "Health, INR 120,000, all 6 docs", "Complete, no flags, no missing")
def _():
    r = claim("Health", 120000, docs=HEALTH_ALL, desc="Admitted for surgery.")
    assert r["status"] == "Complete" and not r["missing_list"] and not r["flags"], r


@test("T05", "Amount-conditional rule (FIR needed from INR 50,000)", "Motor INR 30,000 vs INR 60,000, base docs only", "FIR missing only for 60,000")
def _():
    assert "FIR / Police Report" not in claim(amount=30000, docs=MOTOR_BASE)["missing_list"]
    assert claim(amount=60000, docs=MOTOR_BASE)["missing_list"] == ["FIR / Police Report"]


@test("T06", "Document aliases / casing / spacing", "'claim form; DL ; RC Book; repair estimate; PHOTOS'", "Treated as complete")
def _():
    r = claim(docs="claim form;  DL ; RC Book; repair estimate; PHOTOS")
    assert r["status"] == "Complete", r


@test("T07", "Empty documents cell", "Health INR 20,000, documents = ''", "Incomplete; all 5 always-required docs missing")
def _():
    r = claim("Health", 20000, docs="")
    assert r["status"] == "Incomplete" and r["missing_count"] == 5, r


@test("T08", "Unknown policy type is not guessed", "policy_type = 'Travel'", "Needs Attention; no missing docs invented")
def _():
    r = claim("Travel", docs="Claim Form")
    assert r["status"] == "Needs Attention" and r["missing_list"] == [], r


@test("T09", "Zero / non-numeric amount flagged", "amount = 0 and 'abc'", "Both Needs Attention")
def _():
    assert claim(amount=0, docs=MOTOR_BASE)["status"] == "Needs Attention"
    assert claim(amount="abc", docs=MOTOR_BASE)["status"] == "Needs Attention"


@test("T10", "Duplicate claim_id and late filing flagged", "two rows with the same id; filed 200 days late", "Duplicate flagged on both rows; late-filing flag")
def _():
    df = pd.DataFrame([["A1", "Motor", "30000", "2026-05-01", "2026-05-02", MOTOR_BASE, "x"],
                       ["A1", "Motor", "30000", "2026-05-01", "2026-05-02", MOTOR_BASE, "x"]],
                      columns=checker.REQUIRED_COLUMNS)
    out = checker.evaluate_claims(df, today="2026-12-15")
    assert out["flags"].str.contains("Duplicate").all()
    assert "days after the incident" in claim(inc="2026-01-01", fil="2026-07-20", docs=MOTOR_BASE)["flags"]


@test("T11", "Future dates flagged", "filed 2027-03-01", "Needs Attention, future-date flag")
def _():
    r = claim(fil="2027-03-01", docs=MOTOR_BASE)
    assert "future" in r["flags"], r


@test("T12", "CSV validation: wrong columns, empty file, header-only", "3 bad files", "Clear ClaimsFileError each time")
def _():
    for content, needle in [("a,b\n1,2\n", "missing required column"), ("", "empty"),
                            (",".join(checker.REQUIRED_COLUMNS) + "\n", "no claim rows")]:
        try:
            checker.load_claims(io.StringIO(content))
        except checker.ClaimsFileError as e:
            assert needle in str(e), str(e)
        else:
            raise AssertionError("no error for " + repr(content))


@test("T13", "Redaction removes names, policy no., phone, email, vehicle reg., Aadhaar", "3 sentences with fictional PII", "None of the PII strings survive")
def _():
    text = ("I am Ramesh Kumar, policy no. MOT-2026-45821, phone 98765 43210, ramesh@example.com, "
            "vehicle TN 09 AB 1234. Mr. Arun Prakash and wife of Suresh Subramanian, Aadhaar 2345 6789 0123.")
    out = redact(text)
    for s in ["Ramesh", "MOT-2026-45821", "98765", "example.com", "TN 09", "Arun", "Suresh", "2345 6789"]:
        assert s not in out, (s, out)


@test("T14", "Redaction keeps ordinary descriptive text", "'The policy covers water damage ... 12 March 2026'", "Unchanged")
def _():
    t = "The policy covers water damage. My car was hit near Guindy on 12 March 2026."
    assert redact(t) == t


@test("T15", "Accusatory / non-question AI output is dropped", "4 candidate questions incl. 'You lied' and a statement", "Only the 2 neutral questions kept")
def _():
    qs = ["Could you confirm the incident date?", "You lied about the date, didn't you?",
          "The dates do not match.", "Could the filing date be re-checked?"]
    assert llm.filter_questions(qs) == ["Could you confirm the incident date?", "Could the filing date be re-checked?"]


@test("T16", "Invalid (non-JSON) AI output is handled", "model replies 'Sure! Here you go'", "InvalidAIOutput with a clear message")
def _():
    try:
        llm.summarise(fake_client("Sure! Here you go"), "Motor", "Car hit at signal.")
    except llm.InvalidAIOutput as e:
        assert "JSON" in str(e)
    else:
        raise AssertionError("no error")


@test("T17", "AI summary with decision wording is blocked", "summary says 'claim should be approved'", "InvalidAIOutput")
def _():
    c = fake_client('{"line_1": "Car was hit at a signal.", "line_2": "The claim should be approved."}')
    try:
        llm.summarise(c, "Motor", "Car hit at signal.")
    except llm.InvalidAIOutput:
        return
    raise AssertionError("not blocked")


@test("T18", "Request draft that adds a non-listed document falls back to template", "AI asks for 'Driving License' and also 'RC Copy' (only DL missing)", "Template used; contains exactly the rule-table document")
def _():
    c = fake_client('{"subject": "Documents needed", "body": "Dear Claimant, please send your Driving License and RC Copy. Claims Team"}')
    d = llm.draft_request(c, "Motor", ["Driving License"])
    assert d["source"] == "template" and "RC Copy" not in d["body"] and "Driving License" in d["body"], d


@test("T19", "Request draft with decision wording falls back to template", "AI body says 'your claim cannot be approved until ...'", "Template used")
def _():
    c = fake_client('{"subject": "Docs", "body": "Dear Claimant, your claim cannot be approved until you send the Driving License. Claims Team"}')
    d = llm.draft_request(c, "Motor", ["Driving License"])
    assert d["source"] == "template" and "approv" not in d["body"].lower(), d


@test("T20", "Good AI request draft is accepted unchanged", "valid JSON listing exactly the missing docs", "source == AI")
def _():
    c = fake_client('{"subject": "Documents needed", "body": "Dear Claimant, kindly share your Driving License and Damage Photos. Claims Team"}')
    d = llm.draft_request(c, "Motor", ["Driving License", "Damage Photos"])
    assert d["source"] == "AI", d


@test("T21", "API errors become friendly messages (connection, auth, unexpected)", "3 simulated failures", "LLMError, no traceback text")
def _():
    req = httpx.Request("POST", "https://api.groq.com")
    for exc, needle in [(groq.APIConnectionError(request=req), "Could not reach"),
                        (groq.AuthenticationError("x", response=httpx.Response(401, request=req), body=None), "rejected"),
                        (RuntimeError("boom"), "Unexpected")]:
        try:
            llm.summarise(fake_client(exc=exc), "Motor", "Car hit.")
        except llm.LLMError as e:
            assert needle in str(e), str(e)
        else:
            raise AssertionError("no error")


@test("T22", "Prompt payload sends only redacted text and no claim_id", "summarise() with PII + inspect messages sent", "No PII and no claim id in the payload")
def _():
    sent = {}
    def create(**kw):
        sent.update(kw)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"line_1":"a","line_2":"b"}'))])
    c = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    llm.summarise(c, "Motor", "I am Ramesh Kumar, policy no. MOT-2026-45821. Car hit near Adyar.")
    payload = str(sent["messages"])
    assert "Ramesh" not in payload and "MOT-2026" not in payload and "[NAME]" in payload


@test("T23", "Sample CSV meets the brief", "data/claims.csv", ">= 80 rows, exact columns, both edge cases present, loads cleanly")
def _():
    df = checker.load_claims(ROOT / "data" / "claims.csv")
    assert len(df) >= 80 and list(df.columns) == checker.REQUIRED_COLUMNS
    out = checker.evaluate_claims(df, today="2026-12-15")
    assert out["flags"].str.contains("before the incident").any(), "no filed-before-incident row"
    assert ((out["status"] == "Complete") & (out["missing_count"] == 0)).any(), "no all-documents-present row"


@test("T24", "Counts are computed by pandas and add up", "evaluate sample CSV", "complete + incomplete + needs attention == total")
def _():
    out = checker.evaluate_claims(checker.load_claims(ROOT / "data" / "claims.csv"), today="2026-12-15")
    m = checker.summary_metrics(out)
    assert m["complete"] + m["incomplete"] + m["needs_attention"] == m["total"] == len(out)
    assert abs(m["total_amount"] - out["claim_amount"].sum()) < 1e-6


@test("T25", "No status value or UI text approves/rejects; no committed secrets", "scan repo", "No 'Approved/Rejected' statuses; no gsk_ keys in any file")
def _():
    out = checker.evaluate_claims(checker.load_claims(ROOT / "data" / "claims.csv"), today="2026-12-15")
    assert set(out["status"]) <= {"Complete", "Incomplete", "Needs Attention"}
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".md", ".txt", ".csv", ".toml", ".example", ".json"}:
            assert not re.search(r"gsk_[A-Za-z0-9]{20,}", p.read_text(errors="ignore")), p
    assert not (ROOT / ".env").exists()


def main():
    rows, failed = [], 0
    for tid, name, inp, exp, fn in TESTS:
        try:
            fn()
            res, note = "PASS", ""
        except Exception as e:  # noqa: BLE001
            res, note = "FAIL", f" ({type(e).__name__}: {str(e)[:120]})"
            failed += 1
        rows.append(f"| {tid} | {name} | {inp} | {exp} | **{res}**{note} |")
        print(f"{tid} {res} {name}{note}")
    passed = len(TESTS) - failed
    log = [
        "# Test log", "",
        f"Run: {datetime.now():%Y-%m-%d %H:%M} · command: `python tests/run_tests.py` · {len(TESTS)} tests · **{passed} passed, {failed} failed**", "",
        "These offline tests need no API key. The AI layer is tested with a fake Groq client, "
        "so they cover the guard-rails around AI output rather than model quality "
        "(see `tests/run_live_llm_tests.py` and `test-log-live.md` for live-model checks).", "",
        "| ID | Test | Input | Expected | Result |", "|---|---|---|---|---|", *rows, "",
        "Edge cases required by the brief: **T03** (filed before incident date) and **T04** (every document present).", "",
    ]
    (ROOT / "test-log.md").write_text("\n".join(log), encoding="utf-8")
    print(f"\n{passed}/{len(TESTS)} passed -> test-log.md")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
