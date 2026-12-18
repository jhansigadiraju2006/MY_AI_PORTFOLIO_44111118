"""AI-52 Insurance Claim Completeness Checker (Streamlit)."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import checker
import llm

load_dotenv()
BASE = Path(__file__).parent

st.set_page_config(page_title="Insurance Claim Completeness Checker", page_icon="🛡️", layout="wide")
st.title("🛡️ Insurance Claim Completeness Checker")
st.caption("Rule-based completeness check + AI-written summary and follow-up message.")

# API key: env/.env first, then Streamlit secrets
api_key = os.getenv("GROQ_API_KEY", "")
if not api_key:
    try:
        api_key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        api_key = ""
model = os.getenv("GROQ_MODEL", llm.DEFAULT_MODEL)

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload claims JSON", type=["json"])
    st.write(f"Model: `{model}`")
    if not api_key:
        st.warning("GROQ_API_KEY not set. AI step will fall back to rule-based output.")

try:
    df = checker.load_claims(uploaded if uploaded else BASE / "claims.json")
except Exception as exc:
    st.error(f"Could not read claims JSON: {exc}")
    st.stop()

results = checker.check_all(df)
c1, c2, c3 = st.columns(3)
c1.metric("Total claims", len(results))
c2.metric("Complete", int((results["status"] == "Complete").sum()))
c3.metric("Incomplete", int((results["status"] == "Incomplete").sum()))

st.subheader("All claims")
view = results.copy()
view["missing_fields"] = view["missing_fields"].apply(", ".join)
view["missing_documents"] = view["missing_documents"].apply(", ".join)
st.dataframe(view, use_container_width=True, hide_index=True)

st.subheader("Check a claim with AI")
claim_id = st.selectbox("Select claim", results["claim_id"].tolist())
claim = df[df["claim_id"] == claim_id].iloc[0].to_dict()
rule = results[results["claim_id"] == claim_id].iloc[0].to_dict()

left, right = st.columns(2)
with left:
    st.markdown("**Claim details**")
    st.json(claim)
with right:
    st.markdown("**Rule-based result**")
    st.write(f"Status: **{rule['status']}**  |  Score: **{rule['completeness_score']}%**")
    st.write("Missing fields:", rule["missing_fields"] or "None")
    st.write("Missing documents:", rule["missing_documents"] or "None")

if st.button("Check with AI", type="primary"):
    with st.spinner("Asking the AI..."):
        ai = llm.analyze_claim(claim, rule, api_key=api_key, model=model)
    if ai["ai_ok"]:
        st.success(f"AI status: {ai['status']}")
    else:
        st.warning(ai["error"] or "AI reply unavailable.")
    st.write("**Summary:**", ai["summary"])
    st.write("**Missing items:**", ai["missing_items"] or "None")
    if ai["follow_up_message"]:
        st.text_area("Follow-up message to claimant", ai["follow_up_message"], height=140)
