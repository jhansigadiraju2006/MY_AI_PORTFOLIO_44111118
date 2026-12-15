"""Live Groq tests + the ONE-prompt-change comparison. Needs GROQ_API_KEY (.env or environment).

Run:  python tests/run_live_llm_tests.py
It compares the baseline prompt (prompts/archive/inconsistency_v1.txt) with the improved prompt
(prompts/inconsistency.txt) on 12 labelled claims from data/claims.csv (6 with a real description-vs-date
conflict, 6 consistent), then spot-checks summaries and request drafts. Results are written to
test-log-live.md exactly as measured, whether or not the change helped.
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")
import checker  # noqa: E402
import llm  # noqa: E402

key = os.getenv("GROQ_API_KEY")
if not key:
    sys.exit("GROQ_API_KEY not set. Add it to .env (see .env.example) and re-run.")
client = llm.make_client(key)

cases = json.loads((ROOT / "tests" / "live_cases.json").read_text())
results = checker.evaluate_claims(checker.load_claims(ROOT / "data" / "claims.csv"))
by_id = results.set_index("claim_id")
VERSIONS = {"v1 (baseline)": "archive/inconsistency_v1", "v2 (improved)": "inconsistency"}


def score(prompt, cid, label):
    r = by_id.loc[cid]
    gap = None if r["days_to_file"] is None or r["days_to_file"] != r["days_to_file"] else int(r["days_to_file"])
    try:
        qs = llm.check_inconsistencies_raw(client, r["policy_type"], r["incident_date"],
                                           r["filed_date"], gap, r["description"], prompt)
    except llm.LLMError as e:
        return False, f"error: {e}", []
    tone_ok = all(isinstance(q, str) and q.strip().endswith("?") and llm.is_safe_text(q) for q in qs)
    right = (len(qs) >= 1) if label == "conflict" else (len(qs) == 0)
    ok = tone_ok and right
    why = []
    if not tone_ok: why.append("tone/format")
    if not right: why.append("missed conflict" if label == "conflict" else "false alarm")
    return ok, ", ".join(why) or "ok", qs


rows, totals = [], {v: 0 for v in VERSIONS}
for cid, label in cases.items():
    cells = []
    for vname, prompt in VERSIONS.items():
        ok, why, qs = score(prompt, cid, label)
        totals[vname] += ok
        cells.append(f"{'PASS' if ok else 'FAIL'} ({why}; {len(qs)} q)")
        time.sleep(1)
    rows.append(f"| {cid} | {label} | {cells[0]} | {cells[1]} |")
    print(cid, label, cells)

n = len(cases)
v1, v2 = totals["v1 (baseline)"], totals["v2 (improved)"]
verdict = ("The change HELPED" if v2 > v1 else "The change did NOT help" if v2 < v1
           else "No measurable difference")
print(f"\nv1 {v1}/{n}  v2 {v2}/{n}  -> {verdict}")

# spot checks: summaries and request drafts
summ_ok = 0
for cid in list(cases)[:6]:
    try:
        lines = llm.summarise(client, by_id.loc[cid, "policy_type"], by_id.loc[cid, "description"])
        summ_ok += len(lines) == 2
    except llm.LLMError:
        pass
    time.sleep(1)
need = results[results["missing_count"] > 0].head(6)
ai_ok = 0
for _, r in need.iterrows():
    try:
        ai_ok += llm.draft_request(client, r["policy_type"], r["missing_list"])["source"] == "AI"
    except llm.LLMError:
        pass
    time.sleep(1)

log = [
    "# Live LLM test log", "",
    f"Run: {datetime.now():%Y-%m-%d %H:%M} · model: `{llm.get_model()}` · command: `python tests/run_live_llm_tests.py`", "",
    "## Prompt change (ONE change): description-vs-date questions", "",
    "Change: `prompts/archive/inconsistency_v1.txt` -> `prompts/inconsistency.txt`. The new prompt only allows a question "
    "when the description has a concrete date/time reference/duration that conflicts with the dates, says to return an "
    "empty list otherwise, caps questions at 3, and requires neutral, non-accusatory wording.", "",
    "| Claim | Truth | v1 baseline | v2 improved |", "|---|---|---|---|", *rows, "",
    f"**v1: {v1}/{n} passed · v2: {v2}/{n} passed -> {verdict}.**", "",
    "## Spot checks", "",
    f"- Two-line summaries valid: {summ_ok}/6",
    f"- Request drafts accepted without falling back to the template: {ai_ok}/{len(need)}", "",
    "Single run on a small labelled set; treat the comparison as indicative, not statistically conclusive.", "",
]
(ROOT / "test-log-live.md").write_text("\n".join(log), encoding="utf-8")
print("wrote test-log-live.md")
