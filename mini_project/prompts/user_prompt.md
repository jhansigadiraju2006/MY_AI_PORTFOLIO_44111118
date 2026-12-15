# User prompt template (v1 - baseline)

Claim data (JSON):
{claim_json}

Return a JSON object with exactly these keys:
- "summary": string. Summarise the incident description in 2 short lines (use one line break between them).
- "inconsistency_questions": list of strings. Use `date_observations` and the description/dates to raise points a human should double-check. Phrase EACH item as a polite question that ends with "?". Return [] if there is nothing to check.
- "request_message": string. If `missing_documents` is not empty, write a short polite email body starting with "Dear Claimant," that asks the claimant to share ONLY the documents listed in `missing_documents`, using their exact names, and ends with "Warm regards,\nClaims Support Team". If `missing_documents` is empty, return "".
