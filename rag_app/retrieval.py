from zipfile import BadZipFile
import os
import re

import httpx

from llama_index.core.schema import TextNode
from llama_index.retrievers.bm25 import BM25Retriever

from .ranking import expand_terms, heading_terms, preferred_sources, structural_label, terms
from .semantic import INDEX, SemanticIndex
from .references import (ACT, associated_act, english_query, matches_act, normalize_question,
                         normalize_reference, requested_acts)
from .schemas import Clause, Hit

RELATED_PROVISIONS = {
    # Article 5(1)(b) explicitly refers to the technical-file provision.
    "02006L0042-20260530|Article 5": ("02006L0042-20260530|Annex VII A",),
    # Article 19(1) refers to the installation practices in Annex I point 2.
    "02014L0030-20260530|Article 19(1)": ("02014L0030-20260530|Annex I 2",),
    # Article 1 makes the voltage scope subject to Annex II exclusions.
    "02014L0035-20260530|Article 1": ("02014L0035-20260530|Annex II",),
    "02014L0035-20260530|Annex II": ("02014L0035-20260530|Article 1",),
}


def searchable_text(text):
    return re.sub(r"[\u3400-\u9fff]+", " ", text)


def table_pages(query, acts):
    if not any(matches_act("ISO 3691-4:2023", act) for act in acts):
        return []
    pages = []
    for match in re.finditer(r"\btable\s*(3|a\.[12])(?!\d|\.\d)(?:\s*[,;:]?\s*(?:is\s+)?(?:item|case|row)\s*(\d+))?", query):
        table, number = match.groups()
        if not number:
            prior = re.search(r"(?:item|case|row)\s*(\d+)[a-z]?\s+(?:of|in|from)\s*$", query[:match.start()])
            number = prior[1] if prior else None
        ranges = {"3": [(0, 5, 30), (6, 11, 31), (12, 17, 32), (18, 22, 33), (23, 29, 34)],
                  "a.1": [(1, 4, 49), (5, 9, 50), (10, 12, 51)],
                  "a.2": [(1, 4, 53), (5, 6, 54)]}
        pages.extend(page for lo, hi, page in ranges[table] if not number or lo <= int(number) <= hi)
    return list(dict.fromkeys(pages))


class Retriever:
    def __init__(self, clauses: list[Clause], top_k: int):
        self.semantic = None
        self.mode = "BM25"
        if INDEX.exists() and os.getenv("RAG_SEARCH", "hybrid") != "bm25" and any(c.pdf_page for c in clauses):
            try:
                self.semantic = SemanticIndex(clauses)
                self.mode = "Hybrid"
            except (OSError, KeyError, ValueError, BadZipFile, EOFError):
                self.mode = "BM25 (rebuild semantic index)"
        self.by_key = {clause.key: clause for clause in clauses}
        self.act_ids = {clause.act_id for clause in clauses}
        self.full = any(c.pdf_page for c in clauses)
        self.headings = {c.key: heading_terms(c) for c in clauses}
        self.top_k = min(top_k, len(clauses))
        nodes = [
            TextNode(
                id_=clause.key,
                text=searchable_text("\n".join(
                    [clause.act_id, clause.clause_id, clause.title, *clause.context, clause.text]
                )),
            )
            for clause in clauses
        ]
        self.bm25 = BM25Retriever.from_defaults(nodes=nodes, similarity_top_k=len(nodes))

    def retrieve(self, question: str) -> list[Hit]:
        if not english_query(question):
            return []
        question = normalize_question(question)
        query = normalize_reference(question)
        acts = requested_acts(question)
        act_mentions = list(ACT.finditer(query))
        hints = preferred_sources(query) if self.full and not acts else set()
        if acts and self.full and re.search(r"\b(?:and|compare|versus)\b", query):
            # Mixed named legislation and numbered standards.
            for name in preferred_sources(query):
                if name in self.act_ids and "/" in name and name.lower() not in query:
                    if all("/" not in a for a in acts):
                        acts.add(name)
        extra = expand_terms(query) if self.full else ""
        hits = {}
        for page in table_pages(query, acts):
            options = [c for c in self.by_key.values() if c.act_id == "ISO 3691-4:2023" and c.pdf_page == page]
            if options:
                source = max(options, key=lambda c: len(c.text))
                hits[source.key] = Hit(source, "related")
        for clause in self.by_key.values():
            if acts and not any(matches_act(clause.act_id, act) for act in acts):
                continue
            if clause.pdf_page and not acts:
                continue
            references = [normalize_reference(clause.clause_id)]
            hint = normalize_reference(clause.clause_hint) if clause.clause_hint else None
            if hint:
                references.append(hint)
            if clause.clause_id.startswith("Annex I ") and re.match(r"\d", clause.clause_id[8:]):
                references.append(f"§{clause.clause_id[8:]}")
            for reference in references:
                pattern = re.escape(reference).replace("§", r"§\s*")
                for match in re.finditer(rf"(?<![a-z0-9]){pattern}(?![a-z0-9]|\.\d)", query):
                    act = associated_act(query, *match.span(), act_mentions)
                    if act is None or matches_act(clause.act_id, act):
                        if reference == hint:
                            hits[clause.key] = Hit(clause, "related")
                        else:
                            hits[clause.key] = Hit(clause, "exact")
                        break

        bm25_query = re.sub(r"\be[ -]stop\b", "emergency stop", query)
        if "emergency stop" in bm25_query and re.search(r"\b(?:unlock|release|clear|reset)\w*\b", bm25_query):
            bm25_query += " disengaging restart"
        if extra:
            bm25_query += " " + extra
        if hints or acts:
            bm25_query = re.sub(r"\b(?:driverless|industrial|automated|warehouse) (?:industrial )?(?:trucks?|forklifts?)\b", " ", bm25_query)
        for node in self.bm25.retrieve(searchable_text(bm25_query)):
            if node.score is not None and node.score > 0:
                clause = self.by_key[node.node.node_id]
                if not acts or any(matches_act(clause.act_id, act) for act in acts):
                    hits.setdefault(clause.key, Hit(clause, "bm25", float(node.score)))

        if self.semantic and not any(h.method == "exact" for h in hits.values()):
            try:
                self._rerank(query, acts, hits, hints, extra)
                self.mode = "Hybrid"
            except (httpx.HTTPError, ValueError, KeyError):
                self.mode = "BM25 (local embeddings unavailable)"

        # A long definitions article can score below incidental mentions in short annexes.
        if acts:
            title_query = re.sub(r"\bprocedures\b", "procedure", query)
            for clause in self.by_key.values():
                if clause.retrieval_role != "evidence" or not any(matches_act(clause.act_id, a) for a in acts):
                    continue
                title = normalize_reference(clause.title)
                definition = title == "definitions" and re.search(r"\b(?:define[sd]?|definitions?)\b", query)
                if definition or (len(title.split()) >= 3 and title in title_query):
                    if clause.key not in hits or hits[clause.key].method in {"bm25", "hybrid"}:
                        hits[clause.key] = Hit(clause, "related")
        elif any(c.pdf_page for c in self.by_key.values()):
            # A standard can dominate the ranking even when the question names two
            # different legislative headings. Preserve both topics and both instruments.
            headings = {}
            phrase = re.sub(r"[-‐‑]", " ", query)
            for c in self.by_key.values():
                if c.retrieval_role != "evidence":
                    continue
                title = re.sub(r"^[\d.]+\s+", "", normalize_reference(c.title)).replace("-", " ")
                if len(title.split()) >= 2 and f" {title} " in f" {phrase.strip(' ?.,')} ":
                    headings.setdefault(title, {}).setdefault(c.act_id, c)
            if len(headings) >= 2:
                for sources in headings.values():
                    for c in sources.values():
                        if c.key not in hits or hits[c.key].method in {"bm25", "hybrid"}:
                            hits[c.key] = Hit(c, "related")
        priority = {"exact": 0, "related": 1, "bm25": 2, "hybrid": 2}
        ranked = sorted(hits.values(), key=lambda hit: priority[hit.method])
        # Give each named source a place before filling remaining slots by rank.
        if len(acts) > 1 or (not acts and len(hints) > 1) or (
            acts & {"ISO 10218", "IEC 62443"} and re.search(r"\b(?:parts|compare|both)\b", query)
        ):
            leads = {}
            for hit in ranked:
                if not hints or any(matches_act(hit.clause.act_id, name) for name in hints):
                    leads.setdefault(hit.clause.act_id, hit)
            ranked = list(leads.values()) + [h for h in ranked if leads.get(h.clause.act_id) is not h]
        # Keep explicit references and their linked context ahead of lower-ranked matches.
        expanded = []
        seen = set()
        for index, hit in enumerate(ranked):
            if hit.clause.key in seen:
                continue
            expanded.append(hit)
            seen.add(hit.clause.key)
            if index == 0 or hit.method == "exact" or (
                "2014/35/EU" in acts and hit.clause.act_id == "2014/35/EU"
            ):
                for key in RELATED_PROVISIONS.get(hit.clause.key, ()):
                    if key in self.by_key and key not in seen:
                        linked = hits.get(key)
                        if linked and linked.method == "exact":
                            expanded.append(linked)
                        else:
                            expanded.append(Hit(self.by_key[key], "related", linked.score if linked else None))
                        seen.add(key)
        retained = expanded[:self.top_k]
        included = {hit.clause.key for hit in retained}
        links = {}
        for hit in retained:
            for key in RELATED_PROVISIONS.get(hit.clause.key, ()):
                if key in self.by_key and key not in included:
                    links.setdefault(key, Hit(self.by_key[key], "related"))
        return [*retained, *links.values()]

    def _rerank(self, query, acts, hits, hints, extra):
        # Remove source IDs from semantic text. Restrict both rankings to requested editions.
        focus = ACT.sub(" ", query).strip(" .?!")
        if len(re.findall(r"[a-z]{3,}", focus)) < 2:
            return
        scores = self.semantic.scores(focus)
        dense = sorted((key for key, score in scores.items()
                        if score >= 0.30 and (not acts or any(
                            matches_act(self.by_key[key].act_id, a) for a in acts))),
                       key=scores.get, reverse=True)[:50]
        if not dense:
            return
        lexical = [k for k, h in hits.items() if h.method == "bm25"]
        fused = {}
        for ranking, weight in ((lexical, 1.0), (dense, 0.80)):
            for rank, key in enumerate(ranking, 1):
                fused[key] = fused.get(key, 0.0) + weight / (15 + rank)
        tokens = set(re.findall(r"[a-z]{4,}", focus)) - {"does", "what", "where", "under", "which", "from"}
        keywords = terms(focus + " " + extra)
        preferred = {a for a in self.act_ids if any(matches_act(a, h) for h in hints)}
        label = structural_label(focus)
        for k in fused:
            c = self.by_key[k]
            title = set(re.findall(r"[a-z]{4,}", c.title.lower()))
            fused[k] *= 1 + 0.4 * len(tokens & title) / max(len(tokens), 1)
            if label and c.pdf_page and re.search(r"\b" + re.escape(label) + r"(?!\w|\.\d)", c.text[:140], re.I):
                fused[k] *= 2
            if c.act_id in preferred:
                fused[k] *= 2.2
            heading = self.headings[k]
            if heading and keywords:
                fused[k] *= 1 + 1.6 * len(heading & keywords) / (len(heading) * len(keywords)) ** 0.5
            if c.retrieval_role == "reviewed_standard":
                fused[k] *= 1.15
            if c.source_type in {"slides", "training", "comparison"}:
                fused[k] *= 0.6
        for k in lexical:
            del hits[k]
        for k in sorted(fused, key=fused.get, reverse=True):
            hits.setdefault(k, Hit(self.by_key[k], "hybrid", fused[k]))
