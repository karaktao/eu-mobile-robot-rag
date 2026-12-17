import json
import re
from html import escape
from itertools import groupby

import streamlit as st

from rag_app.config import ROOT, Settings
from rag_app.schemas import GenerationError
from rag_app.service import AnswerService
from rag_app.grounded import eligible, local_chat, synthesize

LABELS = {
    "answered": "Search results",
    "needs_product_info": "More product information required",
    "insufficient_evidence": "Insufficient evidence in the selected corpus",
}
CORPORA = {
    "extended": "Machinery, EMC & low voltage · 75",
    "machinery": "Machinery only · 61",
    "full": "Regulations & local standards library",
}
SCROLL_SCRIPT = """
requestAnimationFrame(() => requestAnimationFrame(() => {
  const panel = document.getElementById("rag-source-heading");
  const reader = document.querySelector(".rag-source-text");
  const match = reader?.querySelector("mark[data-primary]") || reader?.querySelector("mark");
  if (reader && match) {
    reader.scrollTop += match.getBoundingClientRect().top - reader.getBoundingClientRect().top - 28;
  }
  if (FOCUS_PANEL && panel && matchMedia("(max-width: 850px)").matches) {
    panel.scrollIntoView({block: "start"});
    panel.focus({preventScroll: true});
  }
}));
"""


def queue_example(question: str):
    st.session_state["question_text"] = question
    st.session_state["ask_example"] = True


def display_examples(profile):
    with st.container(key="examples"):
        st.html('<h2 class="rag-panel-title">Example questions</h2>')
        if profile == "full":
            for key, example in [
                ("braking", "Show the braking provisions in ISO 3691-4:2023 clause 4.2."),
                ("table", "Where is item 24 in Table 3 of ISO 3691-4:2023?"),
                ("override", "Quote ISO 3691-4:2023 §4.8.2.4 including its continuation."),
            ]:
                st.button(example, key=f"example_{key}", on_click=queue_example, args=(example,), width="stretch")
        with (ROOT / "eval" / "questions.jsonl").open(encoding="utf-8") as questions:
            for case in map(json.loads, questions):
                if case["id"] == "Q10" or (profile == "machinery" and case["id"] in {"Q06", "Q07", "Q08", "Q09"}):
                    continue
                question = case["question"]
                st.button(
                    question, key=f"example_{case['id']}", on_click=queue_example,
                    args=(question,), width="stretch",
                )


def activate_source(reference: str, quotes: tuple[str, ...]):
    st.session_state["source_choice"] = reference
    st.session_state["source_quotes"] = quotes
    st.session_state["source_focus"] = True
    st.session_state["source_revision"] = st.session_state.get("source_revision", 0) + 1


def change_source():
    st.session_state.pop("source_quotes", None)
    st.session_state["source_revision"] = st.session_state.get("source_revision", 0) + 1


def source_preview(text: str, quotes: tuple[str, ...]) -> str:
    spans = []
    for quote in quotes:
        start = text.find(quote) if quote else -1
        if start >= 0:
            spans.append((start, start + len(quote)))
    primary = spans[0][0] if spans else -1
    merged = []
    for start, end in sorted(set(spans)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    html = []
    cursor = 0
    for start, end in merged:
        tag = '<mark data-primary="true">' if start <= primary < end else "<mark>"
        html.extend((escape(text[cursor:start]), tag, escape(text[start:end]), "</mark>"))
        cursor = end
    html.append(escape(text[cursor:]))
    return "".join(html)


def display_result(answer, references, previous_question: str | None = None):
    status = answer.draft.status
    with st.container(key="result"):
        if status == "guidance":
            st.write(answer.draft.message)
            return
        st.subheader("Partial results" if status == "insufficient_evidence" and answer.draft.claims else LABELS[status])
        if answer.draft.message:
            st.caption(answer.draft.message)
        if previous_question:
            st.html(f'<p class="rag-result-meta">Results for {escape(previous_question)}</p>')
        cited_refs = {ref for claim in answer.draft.claims for ref in claim.evidence_ids}
        annex_ref = next(
            (ref for ref, (_, item) in references.items()
             if item.clause.act_id == "2014/35/EU" and item.clause.clause_id == "Annex II"),
            None,
        )
        groups = groupby(answer.draft.claims, key=lambda claim: tuple(sorted(set(claim.evidence_ids))))
        for index, (refs, claims) in enumerate(groups):
            quotes = tuple(claim.text for claim in claims)
            with st.container(key=f"answer_group_{index}"):
                if len(refs) == 1:
                    clause = references[refs[0]][1].clause
                    st.html(f'<p class="rag-result-meta">{escape(clause.act_id)} / {escape(clause.clause_id)}</p>')
                for ref in refs:
                    number, item = references[ref]
                    clause = item.clause
                    title = re.sub(r"^(?:\d+(?:\.\d+)*\.?|[A-Z]\.)\s+", "", clause.title)
                    st.button(
                        title if len(refs) == 1 else f"[{number}] {clause.act_id} / {clause.clause_id}",
                        key=f"cite_{index}_{ref}",
                        help=f"Read {clause.act_id} {clause.clause_id} in the source panel",
                        on_click=activate_source,
                        args=(ref, quotes),
                    )
                paragraphs = "".join(f"<p>{escape(quote)}</p>" for quote in quotes)
                st.html(f'<div class="rag-answer-copy">{paragraphs}</div>')
                if (
                    annex_ref is not None and annex_ref not in cited_refs
                    and any(re.search(r"\bAnnex II\b", quote) for quote in quotes)
                    and any(
                        references[ref][1].clause.act_id == "2014/35/EU"
                        and references[ref][1].clause.clause_id == "Article 1"
                        for ref in refs
                    )
                ):
                    st.button(
                        "2014/35/EU Annex II — exclusions", key=f"related_{index}_{annex_ref}",
                        type="tertiary", on_click=activate_source, args=(annex_ref, ()),
                    )
        for gap in answer.draft.missing_information:
            if status == "needs_product_info":
                st.warning(gap)
            else:
                st.info(gap)


@st.cache_data(show_spinner=False, max_entries=24)
def page_image(path, page_number, rotation, modified):
    import pymupdf

    with pymupdf.open(path) as pdf:
        page = pdf[page_number - 1]
        return page.get_pixmap(matrix=pymupdf.Matrix(1.7, 1.7).prerotate(rotation), alpha=False).tobytes("png")


def display_pdf_page(relative, page_number, rotation=0):
    corpus = ROOT / "corpus"
    path = (corpus / relative).resolve()
    if not path.is_relative_to(corpus) or not path.is_file():
        st.info("The local PDF is unavailable.")
        return
    try:
        st.image(page_image(str(path), page_number, rotation, path.stat().st_mtime_ns),
                 caption=f"Original PDF · page {page_number}", width="stretch")
    except ImportError:
        st.info("Install PyMuPDF to preview the original page.")


def display_library():
    manifest = ROOT / "corpus" / ".local" / "manifest.jsonl"
    if not manifest.is_file():
        return
    docs = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    docs = {doc["document_id"]: doc for doc in docs if doc["status"] == "prepared"}
    if not docs:
        return
    with st.expander("Browse original documents"):
        st.caption("Archive includes non-English originals. Search uses the English index only.")
        doc_id = st.selectbox("Document", list(docs), format_func=lambda key: docs[key]["designation"])
        doc = docs[doc_id]
        with st.form(f"library_{doc_id}"):
            page_number = st.number_input("PDF page", min_value=1, max_value=doc["pdf_pages"], step=1)
            submitted = st.form_submit_button("Open page")
        if submitted:
            st.session_state["library_page"] = (doc_id, page_number)
        if st.session_state.get("library_page", (None,))[0] == doc_id:
            _, page = st.session_state["library_page"]
            sideways = (
                (doc_id == "en-50742-2026" and 44 <= page <= 61)
                or (doc_id == "iso-3691-4-2023" and page in {49, 50, 51, 53, 54})
                or (doc_id == "intertek-13849-training" and page == 37)
            )
            rotation = 90 if sideways else 0
            display_pdf_page(doc["original_path"], page, rotation)


def display_sources(answer, references, focus_source: bool):
    with st.container(key="source_panel"):
        st.html('<h2 id="rag-source-heading" tabindex="-1">Source text</h2>')
        if not references:
            message = (
                "Open a result to read its source."
                if answer is None or answer.draft.status == "guidance" else "No provision is cited for this result."
            )
            st.caption(message)
            return

        cited = {ref for claim in answer.draft.claims for ref in claim.evidence_ids}

        def label(ref):
            number, item = references[ref]
            suffix = "" if ref in cited else " · retrieved"
            return f"[{number}] {item.clause.designation or item.clause.act_id} · {item.clause.location}{suffix}"

        ref = st.session_state.get("source_choice")
        if ref not in references:
            ref = next(iter(references))
            st.session_state["source_choice"] = ref
        if len(references) > 1:
            ref = st.selectbox(
                "Source provision", list(references), format_func=label,
                key="source_choice", on_change=change_source,
            )
        _, item = references[ref]
        clause = item.clause
        selected = st.session_state.get("source_quotes")
        if selected is None:
            selected = tuple(claim.text for claim in answer.draft.claims if ref in claim.evidence_ids)
        quotes = tuple(quote for quote in selected if quote and quote in clause.text)
        if not quotes and clause.act_id == "2014/35/EU" and clause.clause_id == "Article 1" and ref in cited:
            quotes = tuple(line for line in clause.text.splitlines() if "voltage rating" in line)
        st.markdown(f"**{clause.designation or clause.act_id} · {clause.location}**")
        if clause.pdf_page:
            status = {
                "pending": " · extraction pending review",
                "reviewed": " · checked against the original",
            }.get(clause.review_status, "")
            st.caption(f"{clause.source_type.capitalize()} · {clause.language}{status}")
        elif clause.version_date:
            st.caption(f"English consolidated version · {clause.version_date:%d %b %Y}")
        st.html(
            f'<div class="rag-source-title">{escape(clause.title)}</div>'
            f'<div class="rag-source-text" tabindex="0" role="region" aria-label="Source text">'
            f'{source_preview(clause.text, quotes)}</div>'
        )
        if clause.source_url:
            with st.container(key="official_source"):
                st.link_button("Open in EUR-Lex ↗", str(clause.source_url), type="tertiary")
        if clause.pdf_page:
            with st.expander("Original PDF page, including tables and figures"):
                display_pdf_page(clause.source_snapshot, clause.pdf_page, clause.ocr_rotation or 0)
        if quotes or focus_source:
            # Only a Boolean and a counter change in this static script.
            revision = st.session_state.get("source_revision", 0)
            script = SCROLL_SCRIPT.replace("FOCUS_PANEL", "true" if focus_source else "false")
            st.html(f"<script>/* {revision} */{script}</script>", unsafe_allow_javascript=True)


st.set_page_config(page_title="EU Mobile Robot Regulations", layout="wide")
st.html(f'<style>{(ROOT / "ui.css").read_text(encoding="utf-8")}</style>')

try:
    default = Settings.from_env()
except ValueError as error:
    st.error(f"Configuration error. {error}")
    st.stop()

with st.container(key="masthead"):
    brand, scope, settings = st.columns([1.7, 1, 0.28], vertical_alignment="center")
    with brand:
        st.html('<h1 class="rag-brand">EU Mobile Robot Regulations</h1>')
    with scope:
        profile = st.selectbox(
            "Corpus", list(CORPORA), index=list(CORPORA).index(default.profile), format_func=CORPORA.get,
            label_visibility="collapsed",
        )
    with settings, st.popover("Settings"):
        st.write("**Model**")
        st.text(default.model or "Not configured")
        st.caption("Local Ollama" if default.backend == "ollama" else "Cloud API")
        st.caption("English search only. Reference pages require source review.")

with st.container(key="search_box", width=835):
    with st.form("question", border=False):
        field, action = st.columns([5, 1], gap="small", vertical_alignment="center")
        with field:
            question = st.text_input(
                "Search EU regulations", key="question_text", label_visibility="collapsed",
                placeholder="Search in English by requirement, clause or product scenario",
                max_chars=4000,
            )
        with action:
            submitted = st.form_submit_button("Search", type="primary", width="stretch")
    summarize = st.checkbox("Generate an evidence-grounded answer with local Ollama", value=False)
    ask_example = st.session_state.pop("ask_example", False)
    if submitted or ask_example:
        try:
            current = Settings.from_env(profile=profile)
            with st.spinner("Searching regulations…"):
                service = AnswerService(current)
                answer = service.answer(question)
                st.session_state["retrieval_mode"] = service.retriever.mode
        except (ValueError, GenerationError) as error:
            st.session_state.pop("response", None)
            st.error(str(error))
        else:
            st.session_state.summary = ([], "")
            if summarize and eligible(answer.draft):
                with st.spinner("Writing and checking the answer against the excerpts…"):
                    model = current.model if current.backend == "ollama" else "qwen3:4b"
                    st.session_state.summary = synthesize(
                        question, answer.draft, {e.id: e.clause for e in answer.evidence},
                        lambda messages, schema: local_chat(messages, schema, model),
                    )
            st.session_state["response"] = (profile, answer)
            st.session_state["submitted_question"] = question
            st.session_state["source_choice"] = next(
                (ref for claim in answer.draft.claims for ref in claim.evidence_ids),
                answer.evidence[0].id if answer.evidence else None,
            )
            st.session_state.pop("source_quotes", None)
            st.session_state["source_revision"] = st.session_state.get("source_revision", 0) + 1

with st.container(key="workspace"):
    question_column, evidence_column = st.columns([1.85, 1], gap="large")
    with question_column:
        response = st.session_state.get("response")
        answer = response[1] if response and response[0] == profile else None
        references = {}
        if answer:
            by_ref = {item.id: item for item in answer.evidence}
            ordered = dict.fromkeys(ref for claim in answer.draft.claims for ref in claim.evidence_ids)
            if ordered or answer.draft.status == "needs_product_info" or profile == "full":
                ordered.update(dict.fromkeys(by_ref))
            references = {ref: (number, by_ref[ref]) for number, ref in enumerate(ordered, 1)}
            previous = st.session_state["submitted_question"]
            cited_count = len({ref for c in answer.draft.claims for ref in c.evidence_ids})
            st.caption(f"English · {st.session_state.get('retrieval_mode', 'BM25')} · "
                       f"{len(references)} sources · {cited_count} cited")
            sentences, notice = st.session_state.get("summary", ([], ""))
            if sentences:
                st.subheader("Evidence-grounded answer")
                if previous != question:
                    st.text(previous)
                for i, (sentence, refs) in enumerate(sentences):
                    st.text(sentence)
                    for ref in refs:
                        quotes = tuple(c.text for c in answer.draft.claims if ref in c.evidence_ids)
                        st.button(f"[{references[ref][0]}] {by_ref[ref].clause.clause_id}",
                                  key=f"summary_{i}_{ref}", on_click=activate_source, args=(ref, quotes))
                st.caption("AI summary · Check the original wording and conditions below.")
            if notice:
                st.info(notice)
            display_result(answer, references, previous if previous != question else None)
        display_examples(profile)
    with evidence_column:
        display_sources(answer, references, st.session_state.pop("source_focus", False))
        if profile == "full":
            display_library()
