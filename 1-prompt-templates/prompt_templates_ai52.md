# Prompt Engineering: Before-and-After Examples (AI-52 Insurance Claim Checker)

This document organises five prompt exercises from my AI-52 Insurance Claim Completeness Checker mini-project into clear before-and-after examples. The improved prompts make the task, context, constraints and expected output more explicit.

## Evaluation method

Each improved prompt is self-evaluated on a 1-5 scale using five criteria:

- **Clarity:** Is the task stated clearly?
- **Context:** Does the prompt provide the information needed?
- **Constraints:** Are important limits and requirements specified?
- **Output format:** Is the expected response structure defined?
- **Verifiability:** Can the response be checked against clear requirements?

The scores evaluate prompt design, not the factual accuracy of a particular AI response. They are self-assessment scores.

---

## Prompt 1: Designing the completeness rules

**Original / before prompt**

> Tell me what documents are needed for an insurance claim.

**Limitation**

The prompt does not name the claim types, the output format or the level of detail, so the answer is a general essay that cannot be used directly in code.

**Improved / after prompt**

> Act as an insurance claims analyst. For a student mini-project, list the required documents for four claim types: Health, Motor, Home and Life.
>
> Requirements:
> 1. Give 4 to 5 documents per claim type.
> 2. Use lowercase snake_case names such as `claim_form` and `id_proof`, so they can be used as Python dictionary values.
> 3. Present the result as a Python dictionary named `REQUIRED_DOCS`.
> 4. Include the documents every claim needs (claim form and ID proof) in each list.
> 5. State that these are sample rules for a mini-project and not real insurer policy.

**Why the improved prompt is better**

It defines the role, claim types, naming style and output format, so the answer can be pasted straight into `checker.py`.

**Self-evaluation of improved prompt**

| Criterion | Score / 5 |
|---|---:|
| Clarity | 5 |
| Context | 4 |
| Constraints | 5 |
| Output format | 5 |
| Verifiability | 5 |
| **Total** | **24 / 25** |

---

## Prompt 2: Strict JSON claim analysis (the prompt used in `llm.py`)

**Original / before prompt**

> Is this claim complete? <claim data>

**Limitation**

The reply is free text in a different shape every time. The Streamlit app cannot read it reliably, and the AI is not told what rule-based result to compare with.

**Improved / after prompt**

> You are an insurance claims assistant. Check whether a claim is complete. Reply with ONLY a JSON object, no markdown, with keys: "status" ("Complete" or "Incomplete"), "missing_items" (list of strings), "summary" (one or two sentences), "follow_up_message" (short polite message to the claimant asking for what is missing, or an empty string if complete).
>
> Claim details (JSON): <claim JSON>
> Rule-based check result (JSON): <result JSON>
>
> Return the JSON object now.

**Why the improved prompt is better**

It fixes the keys and allowed values, gives the AI the real claim and rule result, and forbids extra text, so the app can parse the reply.

**Self-evaluation of improved prompt**

| Criterion | Score / 5 |
|---|---:|
| Clarity | 5 |
| Context | 5 |
| Constraints | 5 |
| Output format | 5 |
| Verifiability | 5 |
| **Total** | **25 / 25** |

---

## Prompt 3: Follow-up message to the claimant

**Original / before prompt**

> Write a message asking the customer for the missing documents.

**Limitation**

The prompt gives no customer name, no list of missing documents, no tone and no length, so the message is generic and may promise things the company cannot guarantee.

**Improved / after prompt**

> You are a customer support executive at an insurance company. Write a polite, professional message to claimant <claimant_name> about claim <claim_id>.
>
> The following items are missing: <missing_items>.
>
> Requirements:
> 1. Thank the claimant and name the claim ID.
> 2. List each missing item clearly in a short bullet list, using plain words (for example "driving licence" instead of `driving_license`).
> 3. Do not promise approval or a payout date.
> 4. Keep it under 100 words.
> 5. End with a request to reply with the documents.

**Why the improved prompt is better**

It supplies the real data, sets the tone and length, and prevents unsupported promises.

**Self-evaluation of improved prompt**

| Criterion | Score / 5 |
|---|---:|
| Clarity | 5 |
| Context | 5 |
| Constraints | 5 |
| Output format | 4 |
| Verifiability | 5 |
| **Total** | **24 / 25** |

---

## Prompt 4: Debugging a runtime error

**Original / before prompt**

> My code is not working, fix it.

**Limitation**

The prompt has no code, no error message and no expected behaviour, so the AI can only guess.

**Improved / after prompt**

> You are a senior Python developer. The function below should return the list of missing documents for an insurance claim, but it raises `KeyError: 'documents'` when a claim has no `documents` field.
>
> Code: <paste function here>
>
> 1. Explain the cause of the bug in one or two sentences.
> 2. Give the corrected function with short comments.
> 3. Add two pytest test cases: one normal claim and one claim with the field missing.
> 4. Do not change the function name or its parameters.

**Why the improved prompt is better**

It gives the exact error, the expected behaviour and the code, and asks for the fix, the reason and tests together.

**Self-evaluation of improved prompt**

| Criterion | Score / 5 |
|---|---:|
| Clarity | 5 |
| Context | 5 |
| Constraints | 5 |
| Output format | 5 |
| Verifiability | 5 |
| **Total** | **25 / 25** |

---

## Prompt 5: Handling an unexpected AI reply

**Original / before prompt**

> Make my app handle wrong AI answers.

**Limitation**

The prompt does not say what "wrong" means, what the app should do next, or which file is involved.

**Improved / after prompt**

> My Streamlit app calls an AI model and expects a JSON reply with the keys `status`, `missing_items`, `summary` and `follow_up_message`. Sometimes the reply has markdown fences, extra text around the JSON, different key names (such as `missing` instead of `missing_items`), or is not JSON at all.
>
> Write a Python function `parse_ai_json(text)` and a function `normalise(obj, rule_result)` that:
> 1. Remove markdown fences and find the first valid JSON object in the text.
> 2. Map alternate key names to the four expected keys.
> 3. Return the rule-based result as a fallback when the reply cannot be parsed, and never raise an exception.
> 4. Include pytest tests for: plain JSON, fenced JSON, extra text, alternate keys and plain text.

**Why the improved prompt is better**

It lists the exact failure cases and the required fallback behaviour, and asks for tests that prove each case.

**Self-evaluation of improved prompt**

| Criterion | Score / 5 |
|---|---:|
| Clarity | 5 |
| Context | 5 |
| Constraints | 5 |
| Output format | 4 |
| Verifiability | 5 |
| **Total** | **24 / 25** |

---

## Overall learning outcome

These exercises show that prompt quality improves when a prompt includes a role, real input data, constraints, a fixed output format and a way to check the result. For my project, the strict JSON prompt (Prompt 2) and the fallback parsing (Prompt 5) mattered most, because the app needs a predictable reply. A detailed prompt still does not guarantee a correct response, so the app validates and falls back to the rule-based result.
