"""AI-52 Insurance Claim Completeness Checker  (Streamlit + Groq API + Pandas)

CRITICAL RULE: this app never approves or rejects a claim. It only reports completeness
(from a rules table in code) and flags items for a human to review.
"""
import io
import os
from pathlib import Path

import pandas as pd
import streamlit as st

import claim_logic as cl

try:  # optional: load .env for local runs
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODEL_NAME = "openai/gpt-oss-20b"
BASE_DIR = Path(__file__).parent
SAMPLE_CSV = BASE_DIR / "data" / "claims.csv"
PROMPT_DIR = BASE_DIR / "prompts"
MAX_BATCH = 10

st.set_page_config(page_title="Insurance Claim Completeness Checker", page_icon="📋", layout="wide")


# ----------------------------------------------------------------------------- helpers
def get_api_key() -> str | None:
    """GROQ_API_KEY from st.secrets or environment/.env - never hardcoded."""
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:  # no secrets file present
        key = None
    return key or os.getenv("GROQ_API_KEY")


def load_prompt(name: str) -> str:
    text = (PROMPT_DIR / name).read_text(encoding="utf-8")
    # drop the markdown title line so only the instructions are sent
    return "\n".join(ln for ln in text.splitlines() if not ln.startswith("# ")).strip()


def call_groq(row: pd.Series, api_key: str) -> dict:
    """One Groq call for one claim. Sends only the redacted fields the prompt needs."""
    import json
    from groq import Groq

    payload = cl.build_ai_payload(row)
    user_prompt = load_prompt("user_prompt.md").replace("{claim_json}", json.dumps(payload, indent=2))
    client = Groq(api_key=api_key)
    resp = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": load_prompt("system_prompt.md")},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_completion_tokens=2000,
        response_format={"type": "json_object"},
    )
    content = resp.choices[0].message.content
    if not content or not content.strip():
        raise cl.AIOutputError("The AI returned an empty answer.")
    data = cl.parse_ai_json(content)
    return cl.validate_ai_output(data, list(row["missing_documents"]))


def run_ai_for_claim(row: pd.Series, api_key: str | None) -> dict:
    """Returns a result dict; never raises. Falls back to the rule-based template on any problem."""
    missing = list(row["missing_documents"])
    result = {"source": "AI", "summary": "", "inconsistency_questions": [], "request_message": "", "notice": ""}
    if not api_key:
        result.update(source="Template (no API key)", request_message=cl.template_message(missing),
                      notice="No GROQ_API_KEY found, so a rule-based template message was used and no AI summary was made.")
        return result
    try:
        out = call_groq(row, api_key)
        result.update(out)
    except cl.AIOutputError as exc:
        result.update(source="Template (AI output rejected)", request_message=cl.template_message(missing),
                      notice=f"AI output was rejected by the safety checks: {exc} A rule-based template was used instead.")
    except ImportError:
        result.update(source="Template (groq not installed)", request_message=cl.template_message(missing),
                      notice="The 'groq' package is not installed. Run: pip install groq")
    except Exception as exc:  # noqa: BLE001 - API/network/auth/rate-limit errors
        name = type(exc).__name__
        hint = "Check that your GROQ_API_KEY is valid." if "Auth" in name else \
               "Rate limit reached - wait a minute and retry." if "RateLimit" in name else \
               "Please check your internet connection and try again."
        result.update(source="Template (AI call failed)", request_message=cl.template_message(missing),
                      notice=f"The AI service returned an error ({name}). {hint} A rule-based template was used instead.")
    return result


def subject_line(claim_id: str) -> str:
    return f"Subject: Request for additional documents - Claim {claim_id}"


# ----------------------------------------------------------------------------- header
st.title("📋 Insurance Claim Completeness Checker")
st.caption("Generative AI · Mini-Project AI-52 · Streamlit + Groq API + Pandas")
st.info(
    "**Human-in-the-loop:** this tool never approves or rejects a claim. It only reports which documents "
    "are missing (from a fixed rules table) and flags items for a human claims officer to review."
)

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("1. Load claims")
    use_sample = st.checkbox("Use sample file (data/claims.csv)", value=False)
    uploaded = st.file_uploader("Upload claims file (.csv or .json)", type=["csv", "json"])
    st.divider()
    st.header("Settings")
    st.write(f"**Model:** `{MODEL_NAME}`")
    api_key = get_api_key()
    st.write("**GROQ_API_KEY:** " + ("✅ found" if api_key else "❌ not found (template messages only)"))
    with st.expander("Required documents (rules table)"):
        for ptype, docs in cl.RULES_TABLE.items():
            st.markdown(f"**{ptype}:** " + ", ".join(docs))

# ----------------------------------------------------------------------------- load + validate
raw_df = None
try:
    if uploaded is not None:
        raw_df = cl.load_claims(io.BytesIO(uploaded.getvalue()), uploaded.name)
    elif use_sample:
        raw_df = cl.load_claims(str(SAMPLE_CSV))
except cl.DataError as exc:
    st.error(f"❌ {exc}")
    st.stop()

if raw_df is None:
    st.warning("Upload a claims file in the sidebar, or tick **Use sample file**, to begin.")
    st.stop()

st.subheader("Data preview")
st.dataframe(raw_df, height=250)
st.caption(f"{len(raw_df)} rows loaded. Required columns found: {', '.join(cl.REQUIRED_COLUMNS)}")

# ----------------------------------------------------------------------------- evaluate (pandas / rules only)
results = cl.evaluate_claims(raw_df)
counts = cl.summary_counts(results)

st.subheader("Completeness summary (rule-based)")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total claims", counts["total"])
c2.metric("Complete", counts["complete"])
c3.metric("Incomplete", counts["incomplete"])
c4.metric("Needs attention", counts["attention"])
c5.metric("With date review flags", counts["with_review_flags"])
st.dataframe(pd.crosstab(results["policy_type"], results["status"], margins=True, margins_name="Total"))

# ----------------------------------------------------------------------------- filters + table
st.subheader("Claims table")
f1, f2, f3 = st.columns([2, 2, 2])
status_pick = f1.multiselect("Status", [cl.STATUS_COMPLETE, cl.STATUS_INCOMPLETE, cl.STATUS_ATTENTION],
                             default=[cl.STATUS_COMPLETE, cl.STATUS_INCOMPLETE, cl.STATUS_ATTENTION])
ptypes = sorted(results["policy_type"].dropna().astype(str).unique())
type_pick = f2.multiselect("Policy type", ptypes, default=ptypes)
search = f3.text_input("Search claim ID")

view = results[results["status"].isin(status_pick) & results["policy_type"].astype(str).isin(type_pick)]
if search.strip():
    view = view[view["claim_id"].str.contains(search.strip(), case=False, na=False)]

if view.empty:
    st.warning("No claims match the current filters.")
else:
    table = cl.display_table(view)
    st.dataframe(table, height=380)
    st.download_button("⬇️ Download claims table (CSV)", table.to_csv(index=False).encode("utf-8"),
                       file_name="claim_completeness_report.csv", mime="text/csv")

# ----------------------------------------------------------------------------- AI assistance
st.subheader("AI assistance: summary, document request and review questions")
st.caption("Only the redacted description, dates, missing-document list and date observations are sent to the AI. "
           "Names, policy numbers, phone numbers, vehicle numbers, claim IDs and amounts are never sent.")

if "ai_results" not in st.session_state:
    st.session_state["ai_results"] = {}

needs_help = view[view["status"] != cl.STATUS_COMPLETE] if not view.empty else view
options = list(view["claim_id"].astype(str) + " | " + view["status"]) if not view.empty else []

if not options:
    st.info("No claims to show in this section.")
else:
    pick = st.selectbox("Choose a claim", options)
    idx = view.index[options.index(pick)]
    row = results.loc[idx]
    key = f"{idx}:{row['claim_id']}"

    left, right = st.columns(2)
    with left:
        st.markdown(f"**Status:** {row['status']}")
        st.markdown("**Missing documents (from rules table):** " + (", ".join(row["missing_documents"]) or "none"))
        if row["attention_reasons"]:
            for reason in row["attention_reasons"]:
                st.warning(reason)
        if row["review_flags"]:
            st.markdown("**Date observations for human review:**")
            for fl in row["review_flags"]:
                st.write("• " + fl)
    with right:
        st.markdown("**Claimant description (as filed):**")
        st.write(row["description"] if isinstance(row["description"], str) else "_(no description)_")

    b1, b2 = st.columns(2)
    if b1.button("✨ Generate for this claim"):
        with st.spinner("Asking the AI..."):
            st.session_state["ai_results"][key] = run_ai_for_claim(row, api_key)
    batch_ids = list(needs_help.index[:MAX_BATCH]) if not needs_help.empty else []
    if b2.button(f"✨ Generate for first {len(batch_ids)} non-complete claims in view", disabled=not batch_ids):
        prog = st.progress(0.0)
        for n, i in enumerate(batch_ids, 1):
            r = results.loc[i]
            st.session_state["ai_results"][f"{i}:{r['claim_id']}"] = run_ai_for_claim(r, api_key)
            prog.progress(n / len(batch_ids))
        st.success(f"Done: {len(batch_ids)} claims processed (limit {MAX_BATCH} per run).")

    res = st.session_state["ai_results"].get(key)
    if res:
        st.markdown(f"**Source:** {res['source']}")
        if res["notice"]:
            st.warning(res["notice"])
        if res["summary"]:
            st.markdown("**Summary (2 lines):**")
            st.write(res["summary"])
        qs = res["inconsistency_questions"]
        if qs:
            st.markdown("**Points for a human to double-check (questions, not conclusions):**")
            for q in qs:
                st.write("• " + q)
        if res["request_message"]:
            full = subject_line(row["claim_id"]) + "\n\n" + res["request_message"]
            st.markdown("**Request message preview:**")
            st.text_area("Draft (edit before sending)", full, height=280, key=f"msg_{key}")
            st.download_button("⬇️ Download this message (.txt)", full.encode("utf-8"),
                               file_name=f"request_{row['claim_id']}.txt", mime="text/plain", key=f"dl_{key}")
        elif row["missing_documents"] == [] and row["status"] != cl.STATUS_ATTENTION:
            st.success("No missing documents according to the rules table, so no request message is needed.")

    # export every drafted message
    drafted = []
    for k, v in st.session_state["ai_results"].items():
        if v["request_message"]:
            cid = k.split(":", 1)[1]
            drafted.append({"claim_id": cid, "source": v["source"], "message": subject_line(cid) + "\n\n" + v["request_message"]})
    if drafted:
        st.download_button(f"⬇️ Export all {len(drafted)} drafted messages (CSV)",
                           pd.DataFrame(drafted).to_csv(index=False).encode("utf-8"),
                           file_name="request_messages.csv", mime="text/csv")

# ----------------------------------------------------------------------------- footer
st.divider()
st.caption(
    "⚠️ **Responsible AI note:** Completeness is decided only by the rules table in code, not by AI. "
    "AI text is a draft for a human to review and edit. Inconsistencies are shown as questions, never accusations. "
    "This app does not approve, reject or value any claim. Use only synthetic or anonymised data."
)
