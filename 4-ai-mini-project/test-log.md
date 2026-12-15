# Test log

Run: 2026-12-15 15:53 · command: `python tests/run_tests.py` · 25 tests · **25 passed, 0 failed**

These offline tests need no API key. The AI layer is tested with a fake Groq client, so they cover the guard-rails around AI output rather than model quality (see `tests/run_live_llm_tests.py` and `test-log-live.md` for live-model checks).

| ID | Test | Input | Expected | Result |
|---|---|---|---|---|
| T01 | Complete Motor claim (amount < FIR threshold) | Motor, INR 30,000, 5 base docs | Status Complete, nothing missing | **PASS** |
| T02 | Motor claim missing Driving License | Motor, INR 30,000, base docs minus DL | Incomplete; missing == [Driving License] | **PASS** |
| T03 | EDGE: claim filed before the incident date | incident 2026-05-10, filed 2026-05-04, all docs | Needs Attention, flag mentions filed-before-incident | **PASS** |
| T04 | EDGE: claim with every document present (Health, INR 1.2 lakh) | Health, INR 120,000, all 6 docs | Complete, no flags, no missing | **PASS** |
| T05 | Amount-conditional rule (FIR needed from INR 50,000) | Motor INR 30,000 vs INR 60,000, base docs only | FIR missing only for 60,000 | **PASS** |
| T06 | Document aliases / casing / spacing | 'claim form; DL ; RC Book; repair estimate; PHOTOS' | Treated as complete | **PASS** |
| T07 | Empty documents cell | Health INR 20,000, documents = '' | Incomplete; all 5 always-required docs missing | **PASS** |
| T08 | Unknown policy type is not guessed | policy_type = 'Travel' | Needs Attention; no missing docs invented | **PASS** |
| T09 | Zero / non-numeric amount flagged | amount = 0 and 'abc' | Both Needs Attention | **PASS** |
| T10 | Duplicate claim_id and late filing flagged | two rows with the same id; filed 200 days late | Duplicate flagged on both rows; late-filing flag | **PASS** |
| T11 | Future dates flagged | filed 2027-03-01 | Needs Attention, future-date flag | **PASS** |
| T12 | CSV validation: wrong columns, empty file, header-only | 3 bad files | Clear ClaimsFileError each time | **PASS** |
| T13 | Redaction removes names, policy no., phone, email, vehicle reg., Aadhaar | 3 sentences with fictional PII | None of the PII strings survive | **PASS** |
| T14 | Redaction keeps ordinary descriptive text | 'The policy covers water damage ... 12 March 2026' | Unchanged | **PASS** |
| T15 | Accusatory / non-question AI output is dropped | 4 candidate questions incl. 'You lied' and a statement | Only the 2 neutral questions kept | **PASS** |
| T16 | Invalid (non-JSON) AI output is handled | model replies 'Sure! Here you go' | InvalidAIOutput with a clear message | **PASS** |
| T17 | AI summary with decision wording is blocked | summary says 'claim should be approved' | InvalidAIOutput | **PASS** |
| T18 | Request draft that adds a non-listed document falls back to template | AI asks for 'Driving License' and also 'RC Copy' (only DL missing) | Template used; contains exactly the rule-table document | **PASS** |
| T19 | Request draft with decision wording falls back to template | AI body says 'your claim cannot be approved until ...' | Template used | **PASS** |
| T20 | Good AI request draft is accepted unchanged | valid JSON listing exactly the missing docs | source == AI | **PASS** |
| T21 | API errors become friendly messages (connection, auth, unexpected) | 3 simulated failures | LLMError, no traceback text | **PASS** |
| T22 | Prompt payload sends only redacted text and no claim_id | summarise() with PII + inspect messages sent | No PII and no claim id in the payload | **PASS** |
| T23 | Sample CSV meets the brief | data/claims.csv | >= 80 rows, exact columns, both edge cases present, loads cleanly | **PASS** |
| T24 | Counts are computed by pandas and add up | evaluate sample CSV | complete + incomplete + needs attention == total | **PASS** |
| T25 | No status value or UI text approves/rejects; no committed secrets | scan repo | No 'Approved/Rejected' statuses; no gsk_ keys in any file | **PASS** |

Edge cases required by the brief: **T03** (filed before incident date) and **T04** (every document present).
