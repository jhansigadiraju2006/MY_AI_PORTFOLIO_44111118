"""Generate the synthetic sample dataset (data/claims.csv). All data is fictional."""
import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import checker  # noqa: E402

rng = random.Random(52)
PLACES = ["Sholinganallur", "Adyar", "Velachery", "T Nagar", "Anna Nagar", "Tambaram",
          "Guindy", "Porur", "OMR Chennai", "Coimbatore", "Madurai", "Trichy"]
DESCS = {
    "Motor": [
        "My car was hit from behind at a traffic signal near {p} on {d}. The rear bumper and boot are damaged; no injuries.",
        "A two-wheeler skidded on a wet road near {p} on {d}. The front fork and headlamp are damaged.",
        "The vehicle was damaged by a falling tree branch while parked at {p} on {d}.",
        "Another vehicle scraped the left side of my car in a parking lot at {p} on {d}.",
    ],
    "Health": [
        "Admitted to a private hospital in Chennai on {d} with severe abdominal pain; appendectomy done and stayed two days.",
        "Hospitalised on {d} for dengue fever and treated for four days with IV fluids.",
        "Fractured wrist after a fall on {d}; surgery and plating done at a hospital near {p}.",
        "Admitted on {d} for a kidney stone; laser procedure performed and discharged the next day.",
    ],
    "Home": [
        "Water leakage from the upper floor damaged the living-room ceiling and wooden flooring on {d} at {p}.",
        "A short circuit caused a small fire in the kitchen on {d}; cabinets and wiring were damaged.",
        "Heavy rain flooded the ground floor on {d}; furniture and electronics were damaged.",
        "A storm broke two windows and damaged the balcony railing on {d} at {p}.",
    ],
}
PII = {
    "Motor": ["I am Ramesh Kumar, policy no. MOT-2026-45821, contact me on 98765 43210.",
              "Claimant: Mr. Arun Prakash, vehicle TN 09 AB 1234, phone +91 98400 12345."],
    "Health": ["My name is Priya Raman; policy number HLT/2026/778123; email priya.raman@example.com.",
               "Dr. Kavitha Nair treated the patient; policy no. HLT-2026-120045."],
    "Home": ["This is Meena Subramanian, wife of Suresh Subramanian, policy HOM-2026-33901.",
             "I am Karthik Rajan, Aadhaar 2345 6789 0123, registered mobile 9840012345."],
}
CONFLICTS = [  # (type, incident, gap_days, description, drop_docs)
    ("Motor", date(2026, 6, 10), 70, "My car was hit by a truck near Guindy yesterday evening and the front bumper and radiator are damaged.", 0),
    ("Health", date(2026, 8, 18), 12, "Admitted to a private hospital in Chennai on 14 March 2026 for typhoid fever and discharged after five days.", 1),
    ("Home", date(2026, 5, 3), 120, "Last night a short circuit started a fire in the kitchen; the cabinets and wiring were burnt.", 0),
    ("Motor", date(2026, 7, 22), 9, "The two-wheeler was damaged in a fall on 3 January 2026 near Velachery; the headlamp and mudguard need replacement.", 1),
    ("Health", date(2026, 9, 2), 2, "I was hospitalised for three weeks after a road accident and underwent two surgeries.", 0),
    ("Home", date(2026, 4, 14), 1, "The flooding happened about two months ago and damaged the ground-floor furniture and electronics.", 1),
]


def fmt(d):
    return d.strftime("%d %B %Y").lstrip("0")


def rand_amount(t):
    lo, hi = {"Motor": (15000, 250000), "Health": (12000, 400000), "Home": (20000, 500000)}[t]
    return rng.randrange(lo, hi, 500)


def docs_for(t, amount, drop=0):
    docs = checker.required_documents(t, amount)
    if drop:
        for d in rng.sample(docs, min(drop, len(docs) - 1)):
            docs.remove(d)
    return docs


plan = (["complete"] * 34 + ["incomplete"] * 38 + ["filed_before"] * 4 + ["late"] * 3 +
        ["empty_docs", "alias_complete", "unknown_policy", "zero_amount", "empty_desc"] +
        [f"conflict{i}" for i in range(6)])
rng.shuffle(plan)

rows, truth = [], {}
filed_before_n = 0
for i, kind in enumerate(plan):
    cid = f"CLM-{1001 + i}"
    t = rng.choice(checker.POLICY_TYPES)
    inc = date(2026, 1, 5) + timedelta(days=rng.randrange(0, 290))
    gap = rng.randrange(1, 40)
    drop = 0
    desc_override = None
    amount = rand_amount(t)
    extra = []
    truth[cid] = "clean"

    if kind == "incomplete":
        drop = rng.choice([1, 1, 2, 3])
    elif kind == "filed_before":
        gap = -rng.randrange(2, 11)
        drop = 0 if filed_before_n < 2 else 1
        filed_before_n += 1
    elif kind == "late":
        inc = date(2026, 2, 1) + timedelta(days=rng.randrange(0, 120))
        gap = rng.randrange(100, 180)
    elif kind.startswith("conflict"):
        t, inc, gap, desc_override, drop = CONFLICTS[int(kind[-1])]
        amount = rand_amount(t)
        truth[cid] = "conflict"

    docs = docs_for(t, amount, drop)
    desc = desc_override or rng.choice(DESCS[t]).format(p=rng.choice(PLACES), d=fmt(inc))
    ptype = t

    if kind == "empty_docs":
        t = ptype = "Health"; docs = []; amount = rand_amount(t)
        desc = rng.choice(DESCS[t]).format(p="Chennai", d=fmt(inc))
    elif kind == "alias_complete":
        t = ptype = "Motor"; amount = 40000
        docs = ["claim form", " DL ", "RC Book", "repair estimate", "PHOTOS"]
        desc = DESCS[t][0].format(p="Adyar", d=fmt(inc))
    elif kind == "unknown_policy":
        ptype = "Travel"; docs = ["Claim Form", "Passport Copy"]
        desc = f"Checked-in baggage was lost on a flight on {fmt(inc)}."
    elif kind == "zero_amount":
        t = ptype = "Health"; amount = 0; docs = docs_for(t, 0)
        desc = DESCS[t][1].format(p="Chennai", d=fmt(inc))
    elif kind == "empty_desc":
        t = ptype = "Home"; amount = rand_amount(t); docs = docs_for(t, amount); desc = ""

    if kind in ("complete", "incomplete") and rng.random() < 0.09:
        docs.append("Bank Details")  # an unrecognised extra document
    if kind == "complete" and rng.random() < 0.3:
        rng.shuffle(docs)
    rows.append([cid, ptype, amount, inc.isoformat(), (inc + timedelta(days=gap)).isoformat(),
                 "; ".join(docs), desc, kind])

# add fictional personal details to 6 ordinary rows (to exercise the redaction step)
for t in checker.POLICY_TYPES:
    candidates = [r for r in rows if r[1] == t and r[7] in ("complete", "incomplete")]
    for r, sentence in zip(rng.sample(candidates, 2), PII[t]):
        r[6] = f"{r[6]} {sentence}"
        truth[r[0]] = "pii"

out = ROOT / "data" / "claims.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(checker.REQUIRED_COLUMNS)
    for r in rows:
        w.writerow(r[:7])

clean_ids = [cid for cid, k in truth.items() if k == "clean"
             and next(r for r in rows if r[0] == cid)[7] == "complete"][:6]
cases = {cid: "conflict" for cid, k in truth.items() if k == "conflict"}
cases.update({cid: "clean" for cid in clean_ids})
(ROOT / "tests" / "live_cases.json").write_text(json.dumps(cases, indent=2))
print(f"wrote {len(rows)} rows to {out}; live cases: {len(cases)}")
