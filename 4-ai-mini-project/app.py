"""Insurance Claim Completeness Checker - Streamlit UI.

Completeness is decided by rules in checker.py. The Groq LLM only summarises,
drafts polite requests and phrases review questions. The app never approves
or rejects a claim.
"""
import hashlib
import io
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import checker  # noqa: E402
import llm  # noqa: E402

SAMPLE_PATH = Path(__file__).parent / "data" / "claims.csv"
STATUS_COLOURS = {
    "Complete": "background-color:#d1fae5;color:#065f46",
    "Incomplete": "background-color:#fef3c7;color:#92400e",
    "Needs Attention": "background-color:#fee2e2;color:#991b1b",
}

st.set_page_config(page_title="Claim Completeness Checker", page_icon="📋", layout="wide")


def get_api_key():
    """GROQ_API_KEY from Streamlit secrets, else from .env / environment. Never hardcoded."""
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:  # no secrets file configured
        key = None
    return key or os.getenv("GROQ_API_KEY")


@st.cache_resource
def get_client(api_key: str):
    return llm.make_client(api_key)


def style_status(col):
    return [STATUS_COLOURS.get(v, "") for v in col]


def store_draft(idx, draft: dict, claim_id: str) -> None:
    """Save a draft; each new draft gets a new version so its text box starts with the fresh text."""
    prev = ai["requests"].get(idx, {}).get("v", 0)
    ai["requests"][idx] = {
        **draft, "v": prev + 1,
        "text": f"Subject: {draft['subject']} - Claim {claim_id}\n\n{draft['body']}",
    }


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


# ------------------------------------------------------------------ header
st.title("📋 Insurance Claim Completeness Checker")
st.caption(
    "Reports which required documents are missing and flags items for a human reviewer. "
    "**This tool never approves or rejects a claim.** Use synthetic or anonymised data only."
)

api_key = get_api_key()
client = get_client(api_key) if api_key else None

# ----------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("1. Load claims")
    uploaded = st.file_uploader("Upload claims CSV", type=["csv"])
    use_sample = st.checkbox("Use bundled sample data (data/claims.csv)", disabled=uploaded is not None)
    st.header("AI status")
    if client:
        st.success(f"Groq key found · model `{llm.get_model()}`")
    else:
        st.warning("No GROQ_API_KEY found. Rule-based checks work; AI buttons are disabled "
                   "(a standard template can still be used).")
    with st.expander("Required-documents rules table"):
        st.dataframe(checker.rules_for_display(), hide_index=True)
        st.caption("Missing documents are derived from this table only, never from AI judgement.")

raw_bytes = None
if uploaded is not None:
    raw_bytes = uploaded.getvalue()
elif use_sample:
    raw_bytes = SAMPLE_PATH.read_bytes()

if raw_bytes is None:
    st.info("Upload a claims CSV in the sidebar (or tick the sample-data box) to begin.\n\n"
            "Required columns: `" + "`, `".join(checker.REQUIRED_COLUMNS) + "`")
    st.stop()

try:
    claims = checker.load_claims(io.BytesIO(raw_bytes))
except checker.ClaimsFileError as e:
    st.error(str(e))
    st.stop()

# reset cached AI output whenever a different file is loaded
sig = hashlib.md5(raw_bytes).hexdigest()
if st.session_state.get("data_sig") != sig:
    st.session_state["data_sig"] = sig
    st.session_state["ai"] = {"analysis": {}, "requests": {}}
ai = st.session_state["ai"]

results = checker.evaluate_claims(claims)
metrics = checker.summary_metrics(results)

# ----------------------------------------------------------------- preview
st.subheader("2. Uploaded data")
with st.expander(f"Preview of the uploaded file ({len(claims)} rows)", expanded=False):
    st.dataframe(claims, hide_index=True)

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Total claims", metrics["total"])
c2.metric("Complete", metrics["complete"])
c3.metric("Incomplete", metrics["incomplete"])
c4.metric("Needs attention", metrics["needs_attention"])
c5.metric("Total claimed (INR)", f"{metrics['total_amount']:,.0f}")
c6.metric("Average claim (INR)", f"{metrics['average_amount']:,.0f}")
st.caption("Complete = every required document present · Incomplete = one or more required documents missing · "
           "Needs attention = a date, amount, policy-type or data issue a human should look at first.")

tab_table, tab_detail, tab_bulk = st.tabs(["Claims table", "Claim detail & AI", "Bulk request drafts"])

# ------------------------------------------------------------- claims table
with tab_table:
    f1, f2, f3 = st.columns([2, 2, 2])
    status_sel = f1.multiselect("Status", ["Complete", "Incomplete", "Needs Attention"],
                                default=["Complete", "Incomplete", "Needs Attention"])
    ptypes = sorted(results["policy_type"].unique())
    type_sel = f2.multiselect("Policy type", ptypes, default=ptypes)
    id_search = f3.text_input("Search claim ID")

    view = results[results["status"].isin(status_sel) & results["policy_type"].isin(type_sel)]
    if id_search.strip():
        view = view[view["claim_id"].str.contains(id_search.strip(), case=False, regex=False)]

    show_cols = ["claim_id", "policy_type", "claim_amount", "incident_date", "filed_date",
                 "status", "missing_documents", "flags"]
    if view.empty:
        st.info("No claims match the current filters.")
    else:
        st.dataframe(
            view[show_cols].style.apply(style_status, subset=["status"]),
            hide_index=True,
            column_config={"claim_amount": st.column_config.NumberColumn("Claim amount (INR)", format="%.0f")},
        )
        st.caption(f"Showing {len(view)} of {len(results)} claims.")
        st.download_button("⬇️ Download results table (CSV)",
                           csv_bytes(view.drop(columns=["missing_list"])),
                           file_name="claim_completeness_results.csv", mime="text/csv")

    freq = checker.missing_document_frequency(results)
    if not freq.empty:
        st.markdown("**Most frequently missing documents** (counted with pandas)")
        st.bar_chart(freq)

# ------------------------------------------------------------ claim detail
with tab_detail:
    if results.empty:
        st.info("No claims to show.")
    else:
        order = results.index.tolist()
        idx = st.selectbox(
            "Select a claim", order,
            format_func=lambda i: f"{results.at[i, 'claim_id']}  ·  {results.at[i, 'policy_type']}  ·  {results.at[i, 'status']}",
        )
        row = results.loc[idx]

        left, right = st.columns(2)
        with left:
            st.markdown(f"**Status:** {row['status']}")
            st.markdown(f"**Policy type:** {row['policy_type']}  \n**Claim amount:** INR {row['claim_amount']:,.0f}"
                        if pd.notna(row["claim_amount"]) else f"**Policy type:** {row['policy_type']}")
            st.markdown(f"**Incident date:** {row['incident_date']}  \n**Filed date:** {row['filed_date']}")
            st.markdown("**Missing documents (from rules table):**")
            if row["missing_list"]:
                for d in row["missing_list"]:
                    st.markdown(f"- {d}")
            else:
                st.markdown("_None_")
            if row["flags"]:
                st.warning("**Flagged for human review:** " + row["flags"])
            if row["unrecognised_documents"]:
                st.info("Document name(s) not recognised by the rules (please check spelling): "
                        + row["unrecognised_documents"])
        with right:
            st.markdown("**Claimant description (as uploaded):**")
            st.write(row["description"] or "_empty_")

        st.divider()
        st.markdown("#### AI assistance")
        st.caption("Names, policy numbers, phone numbers and similar identifiers are removed from the description "
                   "before it is sent to the model. AI output is a draft for staff to review.")

        # ---- summary + date consistency questions
        b1, b2 = st.columns(2)
        if b1.button("📝 Summarise & check consistency (AI)", disabled=client is None, key=f"an_{idx}"):
            if not str(row["description"]).strip():
                st.info("This claim has no description to summarise.")
            else:
                with st.spinner("Asking the model..."):
                    try:
                        gap = None if pd.isna(row["days_to_file"]) else int(row["days_to_file"])
                        summary = llm.summarise(client, row["policy_type"], row["description"])
                        questions = llm.check_inconsistencies(
                            client, row["policy_type"], row["incident_date"], row["filed_date"],
                            gap, row["description"])
                        ai["analysis"][idx] = {"summary": summary, "questions": questions}
                    except llm.LLMError as e:
                        st.error(str(e))

        res = ai["analysis"].get(idx)
        if res:
            st.markdown("**Two-line summary (AI)**")
            st.write("  \n".join(res["summary"]))
            st.markdown("**Questions for the human reviewer (AI, based on description vs dates)**")
            if res["questions"]:
                for q in res["questions"]:
                    st.markdown(f"- {q}")
                st.caption("These are prompts for review, not findings.")
            else:
                st.success("No description/date questions were raised.")

        # ---- request message
        st.markdown("**Request message for missing documents**")
        if not row["missing_list"]:
            st.info("All required documents are present, so no request message is needed.")
        else:
            m1, m2 = st.columns(2)
            make_ai = m1.button("✉️ Draft request (AI)", disabled=client is None, key=f"rq_{idx}")
            make_tpl = m2.button("✉️ Use standard template", key=f"tp_{idx}")
            if make_ai or make_tpl:
                try:
                    if make_ai:
                        with st.spinner("Drafting..."):
                            draft = llm.draft_request(client, row["policy_type"], row["missing_list"])
                    else:
                        draft = llm.fallback_request(row["policy_type"], row["missing_list"])
                    store_draft(idx, draft, row["claim_id"])
                except llm.LLMError as e:
                    st.error(str(e))
            draft = ai["requests"].get(idx)
            if draft:
                label = "AI draft" if draft["source"] == "AI" else "Standard template"
                st.caption(f"Source: {label}. Please review and edit before sending.")
                if draft["note"]:
                    st.warning(draft["note"])
                text = st.text_area("Message preview (editable)", value=draft["text"],
                                    key=f"msg_{idx}_{draft['v']}", height=260)
                st.download_button("⬇️ Export message (.txt)", text.encode("utf-8"),
                                   file_name=f"request_{row['claim_id']}.txt", mime="text/plain",
                                   key=f"dl_{idx}")

# --------------------------------------------------------------- bulk drafts
with tab_bulk:
    need = results[results["missing_count"] > 0]
    st.write(f"**{len(need)}** claim(s) have missing documents.")
    if need.empty:
        st.info("Nothing to request: no claim has missing documents.")
    else:
        n = st.slider("How many request drafts to generate now", 1, min(len(need), 50), min(len(need), 10))
        use_ai = st.radio("Draft with", ["Standard template (no API)", "AI (Groq)"],
                          horizontal=True, index=1 if client else 0) == "AI (Groq)"
        if use_ai and client is None:
            st.warning("No API key available; choose the template option.")
        elif st.button("Generate request drafts"):
            bar = st.progress(0.0)
            for k, (i, r) in enumerate(need.head(n).iterrows(), start=1):
                try:
                    d = (llm.draft_request(client, r["policy_type"], r["missing_list"])
                         if use_ai else llm.fallback_request(r["policy_type"], r["missing_list"]))
                    store_draft(i, d, r["claim_id"])
                except llm.LLMError as e:
                    st.error(f"Stopped at claim {r['claim_id']}: {e} Drafts made so far are kept below.")
                    break
                bar.progress(k / n)
            bar.empty()

        done = [(i, ai["requests"][i]) for i in need.index if i in ai["requests"]]
        if done:
            table = pd.DataFrame([{
                "claim_id": results.at[i, "claim_id"],
                "policy_type": results.at[i, "policy_type"],
                "missing_documents": results.at[i, "missing_documents"],
                "subject": f"{d['subject']} - Claim {results.at[i, 'claim_id']}",
                "message": d["body"],
                "source": d["source"],
            } for i, d in done])
            st.dataframe(table, hide_index=True)
            st.download_button("⬇️ Export all drafts (CSV)", csv_bytes(table),
                               file_name="request_drafts.csv", mime="text/csv")
