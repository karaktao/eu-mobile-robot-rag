"""Public English Q&A, shared by Streamlit Community Cloud and the local launcher."""
import json
from time import perf_counter
from html import escape
from uuid import uuid4

import streamlit as st

from rag_app.cloud import chat, search
from rag_app.config import ROOT
from rag_app.interpretation import interpret
from rag_app.schemas import GenerationError

MARKET = "What standards must be met before robots can be put into the European market?"
ANSWER = "Answer & interpretation"
ONLY = "Sources only"
state = st.session_state
st.set_page_config(page_title="EU Mobile Robot Regulations", layout="wide")
st.html("""<style>
.stApp {background:#f6f8fb;color:#172b41}
.block-container {max-width:1080px;padding-top:3.5rem}
.stApp [data-testid="stForm"], .st-key-answer_card {background:white;border:1px solid #d9e2ef;
border-radius:16px;padding:1.1rem}
.qa-brand {display:flex;align-items:center;gap:12px;font-weight:700;border-bottom:1px solid #dae2ec;padding-bottom:18px}
.qa-brand b,.st-key-mode label:has(input:checked){background:#20579e;color:white}
.qa-brand b{padding:7px 10px;border-radius:9px}
.qa-brand span {margin-left:auto;color:#536980;font-weight:400;font-size:14px}
.qa-answer{line-height:1.6;font-size:1.08rem;margin-bottom:10px}
.qa-answer a {text-decoration:none;background:#eaf1fb;padding:2px 6px;border-radius:5px;color:#1d5598;font-size:.85rem}
.st-key-clarification {background:#fff7e5;border-left:4px solid #d79720;padding:14px 18px;border-radius:6px}
.st-key-clarification strong{color:#86530d}.st-key-clarification p{margin:6px 0}
.st-key-mode [role=radiogroup]{gap:3px;background:#e9eff7;padding:4px;border-radius:10px;width:fit-content}
.st-key-mode label{margin:0;padding:6px 12px;border-radius:7px;color:#21558f}
.st-key-mode label>div:first-child{position:absolute;opacity:0}
.st-key-mode label:focus-within{outline:2px solid #648ac6}
</style><div class="qa-brand"><b>EU</b>Regulatory Q&amp;A<span>Research prototype</span></div>""")
st.title("EU Mobile Robot Regulations")
st.caption("AGVs & AMRs   /   Machinery, EMC and low voltage   /   75 provisions   /   English")

with st.form("search"):
    col, action = st.columns([5, 1.55], vertical_alignment="bottom")
    question = col.text_area("Ask a question in English", key="query", label_visibility="collapsed",
                             height=100, max_chars=800, placeholder=MARKET)
    submitted = action.form_submit_button("View results →", type="primary", width="stretch")


def choose(q):
    state.query = q
    state.run_example = True


examples = {row["id"]: row["question"] for row in map(
    json.loads, (ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines())}
with st.container(horizontal=True):
    st.caption("Try a question")
    for code, label in (("market", "Market access"), ("Q01", "Q01 · Manufacturer duties"),
                        ("Q04", "Q04 · Technical file"), ("Q10", "Q10 · Missing source")):
        st.button(label, key=code, type="tertiary", on_click=choose, args=(examples.get(code, MARKET),))
with st.expander("More example questions"):
    for code, q in examples.items():
        if code not in {"Q01", "Q04", "Q10"}:
            st.button(q, key=code, on_click=choose, args=(q,), width="stretch")

mode = st.radio("Result view", [ANSWER, ONLY], horizontal=True, key="mode", label_visibility="collapsed")
st.caption("Answer mode sends the question and public provisions to OpenCode Go. Do not enter confidential "
           "information. Sources only runs without external inference.")
example = state.pop("run_example", False)
if submitted or example:
    state.pop("result", None)
    state.pop("interpretation", None)
    try:
        with st.spinner("Searching the public provisions…"):
            draft, hits, route = search(question, False)
        state.result = (question, draft, hits, route)
    except ValueError as error:
        st.warning(str(error))

if "result" in state:
    query, draft, hits, route = state.result
    st.caption("Results for")
    st.text(query)
    cited = set()
    if mode == ANSWER:
        if "interpretation" not in state:
            cache = state.setdefault("reviewed", {})
            fingerprint = (query, tuple((h.clause.key, h.clause.text) for h in hits))
            if fingerprint in cache:
                state.interpretation = cache[fingerprint]
            else:
                initial = interpret(query, draft, hits, None)
                preview = st.empty()
                with preview.container():
                    if initial.direct:
                        st.caption(initial.notice)
                        for point in initial.direct + initial.interpretation:
                            st.text(point.text + "  [" + ", ".join(point.sources) + "]")
                        for gap in initial.clarify:
                            st.warning(gap)
                    elif hits:
                        st.caption("Retrieved provisions · Answer pending")
                        for i, hit in enumerate(hits, 1):
                            c = hit.clause
                            with st.expander(f"S{i} · {c.act_id} / {c.clause_id}"):
                                st.text(c.text)
                started = perf_counter()
                durations = []
                with st.spinner("Writing and checking the answer against the sources…"):
                    def call(messages, schema):
                        if perf_counter() < state.get("retry_auth_after", 0):
                            raise GenerationError("HTTP 401")
                        sent = perf_counter()
                        try:
                            return chat(messages, schema, session_id=state.setdefault("session", str(uuid4())))
                        except GenerationError as error:
                            if "HTTP 401" in str(error):
                                state.retry_auth_after = perf_counter() + 60
                            raise
                        finally:
                            durations.append(perf_counter() - sent)

                    result = interpret(query, draft, hits, call)
                preview.empty()
                if (initial.direct and initial.clarify and "standards catalogue" in initial.clarify[-1]
                        and result.direct and not result.notice):
                    if not any("standard" in p.text.lower() for p in result.direct):
                        initial.notice += "The model did not directly address the standards question."
                        result = initial
                    else:
                        result.clarify = list(dict.fromkeys(initial.clarify + result.clarify))
                        result.partial = True
                state.interpretation = initial if initial.direct and (
                    not result.direct or (not result.interpretation and result.partial and initial.interpretation)
                ) else result
                if state.interpretation is initial and result is not initial:
                    initial.notice += result.notice or "The model could not confirm a complete answer."
                if result.direct and not result.notice and state.interpretation is result:
                    if len(cache) >= 10:
                        cache.pop(next(iter(cache)))
                    cache[fingerprint] = result
                if hits:
                    timing = [f"{label} {elapsed:.1f} s" for label, elapsed in zip(("Draft", "Source check"), durations)]
                    st.caption(" · ".join([f"Answer processing {perf_counter() - started:.1f} s", *timing]))
        result = state.interpretation
        points = result.direct + result.interpretation
        if result.clarify:
            st.markdown("**More information needed**")
        elif points:
            st.markdown("**Provision summary**" if result.notice else
                        "**Partial answer**" if result.partial else "**Answer with cited evidence**")
        if points or result.clarify:
            with st.container(key="answer_card"):
                for title, group in (("Direct answer", result.direct), ("Regulatory interpretation", result.interpretation)):
                    if group:
                        st.subheader("Selected excerpts" if result.notice.startswith("Quoted") else title)
                        for point in group:
                            cited.update(point.sources)
                            links = " ".join(f'<a href="#source-{ref}">{ref}</a>' for ref in point.sources)
                            st.html(f'<div class="qa-answer">{escape(point.text)} {links}</div>')
                if result.clarify:
                    with st.container(key="clarification"):
                        st.markdown("**What to clarify**")
                        for item in result.clarify:
                            if draft and item in draft.missing_information:
                                st.markdown(item)
                            else:
                                st.html(f"<p>{escape(item)}</p>")
                if points and not result.notice:
                    st.caption("Generated with OpenCode Go · DeepSeek V4.1 Flash · Verify the original text.")
        if result.notice:
            st.info(result.notice)
        if draft and draft.message:
            st.info(draft.message)
    elif draft:
        if draft.message:
            st.info(draft.message)
        for gap in draft.missing_information:
            st.warning(gap)
    if hits:
        st.subheader(f"Supporting evidence · {len(cited)}" if cited else f"Retrieved sources · {len(hits)}")
        ordered = sorted(enumerate(hits, 1), key=lambda row: f"S{row[0]}" not in cited)
        for pos, (i, hit) in enumerate(ordered):
            if cited and pos == len(cited):
                st.markdown("**Other retrieved sources**")
            ref, c = f"S{i}", hit.clause
            st.html(f'<div id="source-{ref}" style="scroll-margin-top:5rem"></div>')
            with st.expander(f"{ref}   {c.act_id} / {c.clause_id} — {c.title}", expanded=pos == 0):
                if c.version_date or c.version:
                    st.caption(f"Version · {c.version_date or c.version}")
                if mode == ANSWER and ref in result.matched:
                    st.caption("Matched phrases in this provision")
                    for phrase in dict.fromkeys(result.matched[ref]):
                        st.text(phrase)
                if draft:
                    for claim in draft.claims:
                        if ref in claim.evidence_ids:
                            st.text(claim.text)
                    if draft.claims:
                        st.caption("Full provision")
                st.text(c.text)
                if c.source_url:
                    st.link_button("Open official source", str(c.source_url))
    elif not draft:
        st.info("No matching provision was found.")
st.divider()
st.caption("Research demonstration · Public regulatory texts only. Check the applicable version and product facts.")
st.link_button("Project and report", "https://github.com/karaktao/eu-mobile-robot-rag")
