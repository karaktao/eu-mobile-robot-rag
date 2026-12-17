"""Streamlit Community Cloud entry point. Public sources only."""
import json
import os
from functools import partial
from uuid import uuid4

import streamlit as st

from rag_app.cloud import chat, search
from rag_app.grounded import eligible, synthesize
from rag_app.config import ROOT

st.set_page_config(page_title="EU Mobile Robot Regulations", layout="wide")
st.title("EU Mobile Robot Regulations")
st.caption("English search  ·  75 provisions  ·  Machinery, EMC and low voltage  ·  30 May 2026")
enabled = False
summarize = False
if os.getenv("OPENCODE_API_KEY"):
    summarize = st.checkbox("Generate an evidence-grounded answer", value=False)
    enabled = summarize or st.checkbox("Use OpenCode Go for passage selection only", value=False)
    st.caption("When enabled, OpenCode Go may process your question and public excerpts for selection, writing and review. "
               "Do not enter confidential information.")
else:
    st.caption("Source lookup and rule-based excerpts. No external model is active.")


def choose(q):
    st.session_state.query = q
    st.session_state.run_example = True


with st.form("search"):
    col, action = st.columns([5, 1], vertical_alignment="bottom")
    question = col.text_area("Search by provision or ask a question in English", key="query",
                              height=100, max_chars=800, placeholder="How long must the technical file be available?")
    submitted = action.form_submit_button("Ask" if summarize else "Search", type="primary", width="stretch")
example = st.session_state.pop("run_example", False)
if submitted or example:
    st.session_state.pop("result", None)
    st.session_state.summary = ([], "")
    try:
        with st.spinner("Checking the selected provisions…"):
            draft, hits, mode = search(question, enabled)
        if summarize and eligible(draft):
            with st.spinner("Writing and checking the answer against the excerpts…"):
                clauses = {f"S{i}": hit.clause for i, hit in enumerate(hits, 1)}
                session = st.session_state.setdefault("generation_session", str(uuid4()))
                generate = partial(chat, session_id=session)
                st.session_state.summary = synthesize(question, draft, clauses, generate)
        st.session_state.result = (question, draft, hits, mode)
    except ValueError as exc:
        st.warning(str(exc))

if "result" in st.session_state:
    query, draft, hits, mode = st.session_state.result
    st.caption(f"Passage selection · {mode} · {len(hits)} retrieved sources")
    st.text(query)
    sentences, notice = st.session_state.get("summary", ([], ""))
    if sentences:
        with st.container(border=True):
            st.subheader("Evidence-grounded answer")
            for sentence, refs in sentences:
                st.text(sentence)
                st.markdown(" · ".join(f"[{ref}](#source-{ref})" for ref in refs))
            if not notice:
                st.caption("Generated with OpenCode Go · DeepSeek V4.1 Flash · Check the original excerpts.")
    if notice:
        st.info(notice)
    if draft:
        if draft.message:
            st.info(draft.message)
        for missing in draft.missing_information:
            st.warning(missing)
        if draft.claims:
            st.subheader("Selected excerpts")
            for claim in draft.claims:
                st.caption(", ".join(claim.evidence_ids))
                st.text(claim.text)
    elif hits:
        st.info("These are ranked matches. Check the source text before drawing any conclusion.")
    else:
        st.info("No provisions matched this request.")
    if hits:
        st.subheader("Source text")
        for i, hit in enumerate(hits, 1):
            c = hit.clause
            st.html(f'<div id="source-S{i}"></div>')
            with st.expander(f"S{i}   {c.act_id} / {c.clause_id} — {c.title}", expanded=i == 1 or any(f"S{i}" in ids for _, ids in sentences)):
                st.text(c.text)
                if c.source_url:
                    st.link_button("Open official source", str(c.source_url))

with st.expander("Example questions", expanded="result" not in st.session_state):
    for line in (ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines():
        case = json.loads(line)
        st.button(case["question"], key=case["id"], on_click=choose, args=(case["question"],), width="stretch")
st.divider()
st.caption("Research demonstration only. The local standards collection is excluded. "
           "Verify applicability and the current legal text separately.")
st.link_button("Project and report", "https://github.com/karaktao/eu-mobile-robot-rag")
