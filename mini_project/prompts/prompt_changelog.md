# Prompt change log (ONE prompt change is required by the assignment)

## v1 - baseline (shipped in system_prompt.md + user_prompt.md)
Used for all 10+ tests in test-log.md.

## v2 - the single planned change (apply AFTER the baseline test run)
Weak point to look for during live tests: AI inconsistency questions that are vague
("Is there an issue with the dates?") or that sound like blame.

Change ONLY this one line in `prompts/user_prompt.md`, inside the "inconsistency_questions" bullet.
Replace:
    Phrase EACH item as a polite question that ends with "?".
with:
    Phrase EACH item as a polite question that ends with "?", starts with "Could you please confirm" or "Could the team double-check", and names the two dates or facts being compared.

Then re-run the same live test(s) (tests L1-L4 in test-log.md) and honestly record in test-log.md
whether the questions became clearer. If it did not help, write that.
