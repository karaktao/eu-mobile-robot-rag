import re
from datetime import date
from functools import lru_cache

from pydantic import ValidationError

from .config import Profile, Settings
from .corpus import CORPUS, load_corpus
from .coverage import gap, reference_gap, voltage_decision
from .guidance import basic_guidance
from .prompts import build_messages, build_passages
from .providers import Provider, make_provider
from .references import ACT, english_query, explicit_references, matches_act, normalize_question, normalize_reference, requested_acts
from .ranking import preferred_sources
from .retrieval import Retriever
from .schemas import Answer, Claim, Draft, Evidence, GenerationError, Hit, Passage, PassageSelection

QUESTION_BOUNDARY = re.compile(
    r"(?:\?\s+|,?\s+(?:and|or)\s+)(?="
    r"(?:for how long|how|what|when|where|why|which|who|whether|can|could|does|do|is|are|must|should|may)\b)",
    re.I,
)
REVIEWED_PAGES = {
    "ISO 3691-4:2023": {
        "4.2": (21,), "4.3": (21,), "4.8.1": (23,), "4.8.2.1": (24, 25),
        "4.8.2.2": (25,), "4.8.2.3": (25,), "4.8.2.4": (25, 26),
        "4.8.2.5": (26,), "4.8.2.6": (26,), "4.9": (26, 27, 28, 29), "5.2": (37, 38),
    },
}


STANDARD_RANGE = re.compile(
    r"\d\s*(?:[-—~…]|\b(?:to|through|thru|until)\b)\s*(?:§|clause)?\s*\d", re.I
)


def reviewed_standard_lookup(question, clauses):
    question = normalize_question(question)
    if not english_query(question):
        return None
    acts = requested_acts(question)
    editions = [name for name in REVIEWED_PAGES if acts and all(matches_act(name, act) for act in acts)]
    if len(editions) != 1:
        return None
    edition = editions[0]
    pages = REVIEWED_PAGES[edition]
    remainder = ACT.sub(" ", question)
    if STANDARD_RANGE.search(remainder):
        return None
    # Strip the identifier before looking for integer clauses, including a missing §99.
    if re.search(r"\b(?:19|20)\d{2}\b", remainder):
        return None
    sections = set(re.findall(r"(?<![\d.])\d+(?:\.\d+)+(?!\d|\.\d)", remainder))
    sections.update(re.findall(r"(?:§+|\bclauses?|\bsections?|\band|\bor|,)\s*(\d+)(?!\d|\.\d)", remainder, re.I))
    if not sections or not sections <= pages.keys():
        return None
    ordered = {}
    for clause in clauses:
        if clause.act_id == edition and clause.retrieval_role == "reviewed_standard" and clause.review_status == "reviewed":
            key = clause.clause_id, clause.pdf_page
            if key in ordered:
                return None
            ordered[key] = clause
    keys = [(section, page) for section in sorted(sections) for page in pages[section]]
    if any(key not in ordered for key in keys):
        return None
    hits = [Hit(ordered[key], "exact") for key in keys]
    evidence = [Evidence(f"S{index}", hit) for index, hit in enumerate(hits, 1)]
    message = "Checked English excerpts. Follow the source links for diagrams, tables and application conditions."
    # Only a lookup can be completed by returning the text alone.
    intent = re.sub(r"\b(?:sections?|clauses?)\b|§+|\d+(?:\.\d+)*", " ", remainder, flags=re.I)
    words = set(re.findall(r"[a-z]+", intent.lower()))
    lookup = set("a an and the of for in on from under at to me please can you what does say state show "
                 "give print quote find get display reproduce provide list read return extract tell full "
                 "complete text original wording including its continuation requirements provisions is "
                 "where locate source english exact verbatim according as per standard says require".split())
    topic = set(re.findall(r"[a-z]+", " ".join(hit.clause.title for hit in hits).lower()))
    external_check = bool(words - lookup - topic) or bool(re.search(
        r"\b(?:tables?|figures?|performance levels?|PLr?|safe|pass(?:es)?|permitted|allowed|sufficient|"
        r"certif\w*|compli\w*|conform\w*|our|my|can (?!you)|must|should|may|test records?)\b",
        question, re.I,
    ))
    claims = [
        Claim(text=paragraph.strip(), evidence_ids=[item.id])
        for item in evidence
        for paragraph in re.split(r"\n(?=\n|[a-i1-3]\) |i{1,3}\) |— |NOTE |4\.[39]\.\d|Test [AB] )", item.clause.text)
        if paragraph.strip()
    ]
    if external_check:
        if re.search(r"\b(?:my|our|pass(?:es)?|compli\w*|certif\w*|conform\w*)\b", intent, re.I):
            return Answer(gap("The clause alone cannot establish product conformity. "
                              "Provide product-specific facts and verification records."), hits, evidence)
        if not re.search(r"\b(?:tables?|figures?|performance levels?|PLr?)\b", intent, re.I):
            return Answer(gap("The requested clause is linked for review. Its text alone does not "
                              "establish the requested fact."), hits, evidence)
        missing = ("Only the cited text is available. The additional question is unresolved. "
                   "Check the specific application, test evidence and any referenced tables.")
        return Answer(
            Draft(status="insufficient_evidence", claims=claims, missing_information=[missing], message=message),
            hits, evidence,
        )
    return Answer(Draft(status="answered", claims=claims, missing_information=[], message=message), hits, evidence)


def mixed_sources(evidence):
    """Show exact cross-document excerpts locally, never infer equivalent obligations."""
    claims = []
    for item in evidence:
        clause = item.clause
        if item.hit.method != "exact":
            continue
        if clause.retrieval_role == "evidence":
            claims.append(Claim(text=clause.text, evidence_ids=[item.id]))
        elif clause.retrieval_role == "reviewed_standard" and clause.review_status == "reviewed":
            expected = REVIEWED_PAGES.get(clause.act_id, {}).get(clause.clause_id)
            found = {e.clause.pdf_page for e in evidence if e.hit.method == "exact"
                     and e.clause.retrieval_role == "reviewed_standard" and e.clause.review_status == "reviewed"
                     and (e.clause.act_id, e.clause.clause_id) == (clause.act_id, clause.clause_id)}
            if expected and found == set(expected):
                claims.append(Claim(text=clause.text, evidence_ids=[item.id]))
    return Draft(status="insufficient_evidence", claims=claims,
                 message="Source comparison. Check the scope and edition of each source separately.",
                 missing_information=["The sources do not establish equivalence or product conformity."])


def select_evidence(candidates: list[Hit]) -> list[Hit]:
    unique = {}
    for hit in candidates:
        unique.setdefault(hit.clause.key, hit)
    return list(unique.values())


def question_parts(question: str) -> list[str]:
    # Retain a bounded number of search parts for long or malformed input.
    return [part.strip() for part in QUESTION_BOUNDARY.split(question, maxsplit=3) if part.strip()]


def model_passages(question: str, focus: str, passages: list[Passage]) -> list[Passage]:
    # A single explicit provision and its links define the scope of a direct lookup.
    scoped_query = question if re.match(r"^(?:does|do|is|are|can|could)\s+(?:that|it|they)\b", focus, re.I) else focus
    exact = {item.evidence.id for item in passages if item.evidence.hit.method == "exact"}
    if exact and len(explicit_references(normalize_reference(scoped_query))) == 1 and (
        len(exact) == 1 or len({(p.evidence.clause.act_id, p.evidence.clause.clause_id)
                                for p in passages if p.evidence.id in exact}) == 1
    ):
        return [item for item in passages if item.evidence.hit.method in ("exact", "related")]
    return passages


def get_retriever(profile: Profile, top_k: int) -> Retriever:
    if profile == "full":
        materials = CORPUS / ".local" / "materials.jsonl"
        generation = tuple(
            (path.name, path.stat().st_mtime_ns, path.stat().st_size)
            for path in [materials, materials.parent / "english-v1.npz", *sorted((materials.parent / "originals").glob("*.pdf"))] if path.is_file()
        )
    else:
        generation = None
    return cached_retriever(profile, top_k, generation)


@lru_cache(maxsize=8)
def cached_retriever(profile: Profile, top_k: int, generation: tuple | None) -> Retriever:
    return Retriever(load_corpus(profile), top_k)


def source_draft(passages: list[Passage]) -> Draft:
    return Draft(
        status="answered",
        claims=[Claim(text=item.text, evidence_ids=[item.evidence.id]) for item in passages],
        missing_information=[],
    )


def validate_output(raw: str, passages: list[Passage]) -> Draft:
    try:
        selection = PassageSelection.model_validate_json(raw)
    except ValidationError as error:
        raise GenerationError("The model returned an invalid source selection.") from error
    by_id = {item.id: item for item in passages}
    if set(selection.passage_ids) - by_id.keys():
        raise GenerationError("The model returned an unknown source passage identifier.")
    if not selection.passage_ids:
        return gap("The selected corpus did not supply enough evidence for the requested conclusion.")
    return source_draft([by_id[identifier] for identifier in dict.fromkeys(selection.passage_ids)])


def required_paragraphs(passages: list[Passage], clause_key: str, *prefixes: str) -> list[Passage]:
    source = [passage for passage in passages if passage.evidence.clause.key == clause_key]
    matches = [next((passage for passage in source if passage.text.startswith(prefix)), None)
               for prefix in prefixes]
    if any(passage is None for passage in matches):
        return []
    return [passage for passage in matches if passage is not None]


def targeted_passages(question: str, passages: list[Passage], context: str = "") -> list[Passage] | Draft:
    """Resolve narrow comparison and timing questions from complete source paragraphs."""
    query = question.lower()
    full_query = (context or question).lower()
    focus_refs = {ref.label for ref in explicit_references(normalize_reference(question))}
    if not focus_refs and context:
        isolation_refs = {ref.label for ref in explicit_references(normalize_reference(context))}
    else:
        isolation_refs = focus_refs
    focus_acts = requested_acts(question)
    if isolation_refs == {"annex i 1.6.3"} and not (focus_acts - {"2006/42/EC"}):
        isolation = []
        if re.search(r"\b(?:unplugg?\w*|remov\w* (?:the )?plug)\b", query):
            isolation.append("In the case of machinery capable of being plugged")
        if re.search(r"\b(?:(?:remaining|stored|residual) energy|energy (?:remaining|stored))\b", query):
            isolation.extend(("After the energy is cut off", "As an exception to the requirement"))
        if isolation:
            return required_paragraphs(passages, "02006L0042-20260530|Annex I 1.6.3", *isolation)
    if (focus_refs == {"annex i 1.5.1"} and not (focus_acts - {"2006/42/EC"})
        and "conformity assessment" in query and re.search(r"\belectrical hazards?\b", query)
        and re.search(r"\b(?:govern\w*|appl(?:y|ies|icable))\b", query)):
        return required_paragraphs(
            passages, "02006L0042-20260530|Annex I 1.5.1",
            "Where machinery has an electricity supply", "The safety objectives set out",
        )
    if (focus_acts == {"2014/35/EU"} and focus_refs == {"article 1"}
        and re.search(r"\b(?:scope (?:test|criteria)|voltage (?:limits?|range))\b", query)
        and not re.search(r"\b(?:list|which|where|examples?)\b.{0,55}\bexclusions?\b", query)):
        return required_paragraphs(passages, "02014L0035-20260530|Article 1", "This Directive shall apply")
    if "fixed installation" in full_query and re.search(
        r"\b(?:emc|electromagnetic compatibility)\b|2014/30", full_query
    ):
        fixed_installation = []
        if re.search(r"\b(?:install|assembl|connect)\w*\b", query) and "component" in query:
            fixed_installation.extend(passage for passage in passages
                                      if passage.evidence.clause.act_id == "2014/30/EU"
                                      and passage.evidence.clause.clause_id == "Annex I 2"
                                      and passage.text.startswith("A fixed installation shall be installed"))
        if re.search(r"\b(?:how long|retention|how many years)\b", query) and re.search(
            r"\b(?:document\w*|records?)\b", full_query
        ):
            fixed_installation.extend(passage for passage in passages
                                      if passage.evidence.clause.act_id == "2014/30/EU"
                                      and passage.evidence.clause.clause_id == "Article 19(1)"
                                      and passage.text.startswith("The good engineering practices"))
        if fixed_installation:
            return fixed_installation
    if "operational stop" in query and "actuator" in query and not re.search(
        r"\b(?:normal stop|emergency stop|compare|contrast|difference)\b", query
    ):
        operational_stop = [passage for passage in passages
                            if passage.evidence.clause.clause_id == "Annex I 1.2.4.2"]
        if operational_stop:
            return operational_stop
    if re.search(r"\b(?:order|hierarchy|prioriti[sz]\w*|priority)\b", query) and re.search(
        r"\b(?:inherent\w*|residual risks?|safe\w* design)\b", query
    ):
        hierarchy = [passage for passage in passages
                     if passage.evidence.clause.clause_id == "Annex I 1.1.2"
                     and passage.text.startswith("(b) In selecting the most appropriate methods")]
        if hierarchy:
            return hierarchy
    travel_pattern = r"\btravel(?:l?ing)?\b"
    emergency_pattern = r"\b(?:emergency[ -]+stop|e[ -]?stop)\b"
    if re.search(emergency_pattern, full_query) and not re.search(travel_pattern, full_query):
        prefixes = []
        if re.search(r"\b(?:releas|reset|disengag|unlatch|unlock)\w*\b", query) and re.search(
            r"\b(?:re-?start|start|resum|mov)\w*\b", query
        ):
            prefixes.append("Once active operation of the emergency stop device")
        if re.search(r"\b(?:replac\w*|substitut\w*|instead of|in place of|dispense with|still required)\b", query) and re.search(
            r"\b(?:guards?|guarding|safeguard\w*|protect\w*)\b", query
        ):
            prefixes.append("Emergency stop devices must be a back-up")
        emergency = [passage for passage in passages
                     if passage.evidence.clause.clause_id == "Annex I 1.2.4.3"
                     and passage.text.startswith(tuple(prefixes))]
        if emergency:
            return emergency
    if re.search(r"technical (?:file|documentation)", query) and re.search(
        r"\b(?:how long|how many years|retention)\b", query
    ):
        return [
            passage for passage in passages
            if passage.evidence.clause.key == "02006L0042-20260530|Annex VII A"
            and passage.text.startswith("2. The technical file")
        ]
    if re.search(r"\barticle\s+5\s*\(1\)", query) or (
        re.search(r"\b(?:before|prior to)\b", query) and re.search(r"\b(?:placing|putting)\b", query)
    ):
        market = [
            passage for passage in passages
            if passage.evidence.clause.key == "02006L0042-20260530|Article 5"
            and passage.text.startswith("1. Before placing machinery")
        ]
        if market and not re.search(r"\bpartly completed\b", query):
            return market
    travel_topic = re.search(travel_pattern, query)
    emergency_topic = re.search(emergency_pattern, query)
    validation_signal = re.search(r"\bvalidation signal\b", query)
    if validation_signal or (travel_topic and (emergency_topic or re.search(r"\b(?:stop\w*|1\.2\.4)\b", query))):
        travel = [passage for passage in passages
                  if passage.evidence.clause.key == "02006L0042-20260530|Annex I 3.3.3"]
        if validation_signal:
            return [passage for passage in travel if passage.text.startswith(("Remote-controlled", "Section 1.2.4"))]
        if travel or emergency_topic:
            exception = [passage for passage in travel if passage.text.startswith("Section 1.2.4")]
            general = [passage for passage in travel if not passage.text.startswith(("Section 1.2.4", "Remote-controlled"))]
            emergency_points = (
                ("Machinery must be fitted", "the general emergency-stop requirement"),
                ("The following exceptions", "the exceptions to the general emergency-stop requirement"),
            )
            if emergency_topic:
                emergency_points += (
                    ("Once active operation of the emergency stop device", "whether releasing the emergency stop restarts the machinery"),
                    ("Emergency stop devices must be a back-up", "the relationship between emergency stop and other safeguards"),
                )
            emergency_prefixes = tuple(prefix for prefix, _ in emergency_points)
            emergency = [
                passage for passage in passages
                if passage.evidence.clause.key == "02006L0042-20260530|Annex I 1.2.4.3"
                and passage.text.startswith(emergency_prefixes)
            ]
            selected = [*exception, *general, *emergency]
            if emergency_topic:
                missing = []
                if not exception or not general:
                    missing.append("The selected evidence is missing the travelling-function requirements or their exception to the general stopping rules.")
                missing.extend(
                    f"The selected evidence does not show {description}."
                    for prefix, description in emergency_points
                    if not any(passage.text.startswith(prefix) for passage in emergency)
                )
                if missing:
                    partial = source_draft(selected)
                    return Draft(status="insufficient_evidence", claims=partial.claims, missing_information=missing)
            return selected
    return []


class AnswerService:
    def __init__(self, settings: Settings, provider: Provider | None = None):
        self.retriever = get_retriever(settings.profile, settings.top_k)
        self.settings = settings
        self.provider = provider

    def retrieve(self, question: str) -> list[Hit]:
        question = normalize_question(question)
        if not english_query(question):
            return []
        candidates = self.retriever.retrieve(question)
        parts = question_parts(question)
        if len(parts) < 2:
            return candidates

        # Preserve the full-query results and retain a lead result for each focus.
        acts = requested_acts(question)
        for part in parts:
            lead = next((hit for hit in self.retriever.retrieve(part)
                         if not acts or any(matches_act(hit.clause.act_id, act) for act in acts)), None)
            if lead is not None:
                candidates.append(lead)
        return select_evidence(candidates)

    def answer(self, question: str, candidates: list[Hit] | None = None) -> Answer:
        question = normalize_question(question.strip())
        if not question or len(question) > 4000:
            raise ValueError("Enter a question of 1–4000 characters.")
        if not english_query(question):
            return Answer(gap("Please enter a question in English. No search was run."), [], [])
        if message := basic_guidance(question):
            return Answer(Draft(status="guidance", claims=[], missing_information=[], message=message), [], [])
        if self.settings.profile == "full":
            if reviewed := reviewed_standard_lookup(question, self.retriever.by_key.values()):
                return reviewed
        today = date.today()
        if coverage := reference_gap(question, self.retriever.by_key.values(), today):
            return Answer(coverage, [], [])

        parts = question_parts(question)
        if candidates is None:
            candidates = self.retrieve(question)
        if not candidates:
            return Answer(gap("No matching provision was retrieved from the selected corpus."), [], [])
        evidence = [
            Evidence(f"S{index}", hit)
            for index, hit in enumerate(select_evidence(candidates), 1)
        ]
        if self.settings.profile == "full":
            # Use local PDF material for source discovery. Only traceable legislation
            # enters the answer pipeline or an external provider.
            eligible = [item for item in evidence if item.clause.retrieval_role == "evidence"]
            mixed = any(item.clause.retrieval_role != "evidence" for item in evidence) and len(requested_acts(question)) > 1
            if mixed or evidence[0].clause.retrieval_role != "evidence" or not eligible:
                if mixed:
                    return Answer(mixed_sources(evidence), candidates, evidence)
                if (any(m["standard"] for m in ACT.finditer(question))
                        and STANDARD_RANGE.search(ACT.sub(" ", question))):
                    return Answer(gap("The full clause range has not been verified. "
                                      "Endpoint matches alone do not cover the intervening sections."),
                                  candidates, evidence)
                return Answer(
                    gap("Open the matching source pages to verify the text. These results are reference material and do not support an automated compliance conclusion."),
                    candidates, evidence,
                )
            evidence_for_answer = eligible
        else:
            evidence_for_answer = evidence
        if coverage := reference_gap(
            question, [item.clause for item in evidence_for_answer], today, retrieved=True
        ):
            return Answer(coverage, candidates, evidence)
        if len(parts) == 1 and (decision := voltage_decision(question, evidence_for_answer)):
            return Answer(decision, candidates, evidence)

        passages = build_passages(evidence_for_answer)
        provider = self.provider
        claims = []
        missing = []
        seen = set()
        for part in parts:
            matched = None
            if len(parts) > 1 and (decision := voltage_decision(part, evidence_for_answer)):
                result = decision
                matched = decision
            elif matched := targeted_passages(part, passages, question):
                result = matched if isinstance(matched, Draft) else source_draft(matched)
            else:
                if provider is None:
                    provider = make_provider(self.settings)
                focus = part if len(parts) > 1 else None
                selectable = model_passages(question, part, passages)
                messages = build_messages(question, selectable, focus)
                result = validate_output(provider.generate(messages, [item.id for item in selectable]), selectable)
            for claim in result.claims:
                key = (claim.text, tuple(claim.evidence_ids))
                if key not in seen:
                    seen.add(key)
                    claims.append(claim)
            if result.missing_information:
                if len(parts) > 1 and not isinstance(matched, Draft):
                    missing.append(f"No directly supporting passage was selected for: {part}")
                else:
                    missing.extend(result.missing_information)
        # A retrieved source does not cover a subquestion unless it is actually cited.
        if claims and not missing:
            cited = {key for claim in claims for key in claim.evidence_ids}
            selected = [item.clause for item in evidence_for_answer if item.id in cited]
            refs = explicit_references(normalize_reference(question))
            if self.settings.profile == "full" and not requested_acts(question):
                laws = {name for name in preferred_sources(question.lower()) if "/" in name}
                if len(laws) > 1:
                    absent = laws - {clause.act_id for clause in selected}
                    if absent:
                        missing.append("No supporting passage selected for " + ", ".join(sorted(absent)) + ".")
            if len(requested_acts(question)) > 1 or len(refs) > 1:
                if uncovered := reference_gap(question, selected, today, retrieved=True):
                    missing.extend(uncovered.missing_information)
        draft = Draft(status="insufficient_evidence" if missing else "answered",
                      claims=claims, missing_information=missing)
        if (self.settings.profile == "full" and not requested_acts(question)
                and {"2006/42/EC", "2023/1230"} <= {item.clause.act_id for item in evidence}):
            draft.message = ("Both the Machinery Directive and Machinery Regulation matched. "
                             "Check the instrument and placement date before applying these excerpts.")
        return Answer(draft, candidates, evidence)
