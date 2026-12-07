# Test Log - AI-52 Insurance Claim Completeness Checker

Run the automated tests yourself with `python tests/test_logic.py`.
Dataset used: `data/claims.json` / `data/claims.csv` (91 synthetic rows).

## Part A - Automated tests (rule engine, redaction, AI safety guards)
These need no API key. Results below are the real output of `python tests/test_logic.py`
(25 tests, includes the two required edge cases T01 "every document present" and T02 "filed before incident date").

| Test # | What is tested | Result | Evidence |
|---|---|---|---|
| T01 | claim with every document present -> Complete (edge case from the brief) | PASS | status=Complete |
| T02 | claim filed before the incident date -> Needs Attention (edge case from the brief) | PASS | status=Needs Attention |
| T03 | Motor claim missing documents -> exact list from rules table | PASS | missing=['Policy Copy', 'Driving License'] |
| T04 | Health claim missing documents | PASS | missing=['Policy Copy', 'ID Proof', 'Discharge Summary'] |
| T05 | Home claim with many missing docs | PASS | missing=['Claim Form', 'Policy Copy', 'Ownership Proof'] |
| T06 | messy spelling/case/aliases still count as present (RC, licence, Police Report, photos...) | PASS | status=Complete, missing=[] |
| T07 | null documents -> everything missing, no crash | PASS | missing_count=6 |
| T08 | unknown policy type -> needs attention, not guessed | PASS | status=Needs Attention |
| T09 | missing description, null amount, zero amount -> needs attention | PASS | 1086/1087/1088 flagged |
| T10 | duplicate claim_id flagged on both rows | PASS | both CLM-1001 rows flagged |
| T11 | 'yesterday' vs 140-day gap -> review flag (inconsistency between description and dates) | PASS | flags=2 |
| T12 | explicit description date different from incident_date -> flag | PASS | date mismatch flagged |
| T13 | redaction removes name, policy no., phone, vehicle number | PASS | My name is [NAME REMOVED] and my policy number is [POLICY NUMBER REMOVED]. Contact [NAME R |
| T14 | EVERY description in the dataset is clean after redaction | PASS | no PII patterns left in any description |
| T15 | AI payload never contains claim_id or amount | PASS | {"policy_type": "Home", "incident_date": "2026-03-09", "filed_date": "2026-04-03 |
| T16 | empty file / wrong columns -> clear error | PASS | The uploaded file is empty. / This does not look like a claims file. M |
| T17 | summary counts come from pandas and add up | PASS | {'total': 91, 'complete': 30, 'incomplete': 52, 'attention': 9, 'with_review_flags': 14} |
| T18 | guardrail: AI that approves/rejects is blocked | PASS | The summary contained decision/approval language, which is not allowed. |
| T19 | guardrail: inconsistencies must be questions, not accusations | PASS | statement and accusation both blocked |
| T20 | guardrail: message must contain every missing doc and no extra doc | PASS | Request message does not mention: Policy Copy. |
| T21 | guardrail: no message is allowed when nothing is missing | PASS | message forced to empty |
| T22 | invalid AI output (not JSON / missing keys) -> handled | PASS | both rejected |
| T23 | valid output passes through | PASS | accepted |
| T24 | fallback template is polite, lists each missing doc, and has no decision language | PASS | ok |
| T25 | dataset size requirement | PASS | 91 rows |

## Part B - Live AI tests (needs your GROQ_API_KEY) - TO BE FILLED BY YOU
These call the real model `openai/gpt-oss-20b`, so they could not be run when this project was packaged.
Run each in the app (tick "Use sample file" -> pick the claim -> "Generate for this claim") and write Pass/Fail honestly.

| Test # | Input (claim) | Expected result | Actual result (Pass/Fail) | Notes |
|---|---|---|---|---|
| L1 | CLM-1029 (Motor, missing Policy Copy + Driving License) | 2-line summary; polite message asking ONLY for those 2 documents; source shows "AI" | _not run yet_ | |
| L2 | CLM-1080 ("accident happened yesterday", filed 140 days later) | Date concern appears as a QUESTION; no accusation; no approve/reject words | _not run yet_ | |
| L3 | CLM-1003 (description contains name + policy number) | Summary/message contain no name or policy number | _not run yet_ | |
| L4 | CLM-1004 (all documents present) | No request message; "No missing documents" success note | _not run yet_ | |

## Part C - ONE prompt improvement and re-test - TO BE FILLED BY YOU
1. Baseline = prompt v1 (`prompts/system_prompt.md`, `prompts/user_prompt.md`).
2. Make the single change described in `prompts/prompt_changelog.md` (v2) and save.
3. Re-run L2 (and L1-L4 if time allows).
4. Replace this paragraph with 2 honest lines: what changed, and whether the questions became clearer. If it did not help, say so.

_Result:_ not run yet.
