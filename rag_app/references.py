import re
import unicodedata
from dataclasses import dataclass

ACT = re.compile(
    r"(?<![\d/])(?:"
    r"(?P<label>directive|regulation|decision)\s+(?:\((?:eu|ec|eec)\)\s*)?"
    r"(?P<official>\d{2,4}\s*/\s*\d+(?:\s*/\s*(?:euratom|eec|ec|eu))?)"
    r"|(?P<number>\d{2,4}\s*/\s*\d+\s*/\s*(?:euratom|eec|ec|eu)|2023\s*/\s*1230|2006\s*/\s*42|2014\s*/\s*(?:30|35))"
    r"|(?P<standard>(?:(?:en\s+)?(?:iso(?:\s*/\s*iec)?(?:(?:\s+|\s*/\s*)tr)?|iec)|en|gb\s*/\s*t)\s*"
    r"\d+(?:-\d+)*(?::\d{4})?))(?![\d/])",
    re.I,
)
ACT_NAMES = {
    "2006/42": "2006/42/EC",
    "2014/30": "2014/30/EU",
    "2014/35": "2014/35/EU",
    "2023/1230": "2023/1230",
}
ARTICLE = re.compile(r"(?<![a-z0-9])article\s+(\d+[a-z]?)(?:\s*\((\d+)\))?(?![a-z0-9])", re.I)
CLAUSE_REFERENCE = re.compile(
    r"(?<![a-z0-9])annex\s+[ivxlcdm]+(?:\s+(?:general principles|\d+(?:\.\d+)*(?:\.[a-z])?|[ab](?![a-z])))?"
    r"|§\s*\d+(?:\.\d+)+",
    re.I,
)


@dataclass(frozen=True)
class Reference:
    label: str
    act: str | None


def standard_name(value: str) -> str:
    value = re.sub(r"\s*/\s*", "/", value.upper())
    value = re.sub(r"(?<=[A-Z])(?=\d)", " ", value).replace("/TR ", " TR ")
    value = " ".join(value.split())
    if value.startswith("GB/T"):
        return re.sub(r"-(\d{4})$", r":\1", value)
    return value.removeprefix("EN ") if value.startswith("EN ISO ") else value


def act_name(match: re.Match) -> str:
    if match["standard"]:
        return standard_name(match["standard"])
    raw = re.sub(r"\s+", "", (match["official"] or match["number"]).upper())
    parts = raw.split("/")
    return ACT_NAMES.get("/".join(parts[:2]), raw) if len(parts) == 2 else raw


def normalize_question(text: str) -> str:
    # Preserve the requested edition when punctuation or typography differs.
    text = unicodedata.normalize("NFKC", text).translate(str.maketrans("‐‑–−", "----"))
    return re.sub(
        r"(?i)\b((?:ISO(?:/IEC)?(?:[/ ]TR)?|IEC|EN)\s*\d+(?:-\d+)*?)"
        r"(?:\s*:\s*|\s*\(\s*|\s+(?:edition\s+)?|\s*[-/]\s*)((?:19|20)\d{2})\b(?:\s+edition)?\)?",
        r"\1:\2", text,
    )


def english_query(text: str) -> bool:
    return not re.search(r"[\u3400-\u9fff]", text)


def requested_acts(question: str) -> set[str]:
    text = normalize_question(question)
    mentions = list(ACT.finditer(text))
    # A bibliographic lookup asks about the host, not for the cited work's text.
    if len(mentions) == 2 and all(m["standard"] for m in mentions):
        between = text[mentions[0].end():mentions[1].start()]
        if re.search(r"\b(?:cites?|citing|derived from|references?|refers? to)\s*(?:alongside\s*)?$", between, re.I) and not re.search(
            r"\b(?:compare|both|versus|requirements of|text of)\b|[?;]", text[:mentions[1].start()], re.I
        ) and not text[mentions[1].end():].strip(" .?"):
            mentions.pop()
    return {act_name(match) for match in mentions}


def matches_act(act_id: str, requested: str) -> bool:
    if act_id == requested or act_id.partition(":")[0] == requested:
        return True
    # A series name can retrieve its parts. Never relax a part or dated edition.
    return requested in {"ISO 10218", "IEC 62443", "ISO 3691"} and act_id.startswith(requested + "-")


def normalize_reference(text: str) -> str:
    text = re.sub(r"\b(annex\s+[ivxlcdm]+)(?:,\s*|\s+)point\s+(?=\d)", r"\1 ", text, flags=re.I)
    text = re.sub(r"\b(annex\s+[ivxlcdm]+)\s*,?\s*part\s+([a-z])\b", r"\1 \2", text, flags=re.I)
    text = re.sub(r"(?<=\d)\s+§\s*(?=\d)", " ", text)
    text = re.sub(r"(\bannex\s+[ivxlcdm]+)\s*§\s*(?=\d)", r"\1 ", text, flags=re.I)
    return " ".join(text.lower().split())


def associated_act(query: str, start: int, end: int, mentions: list[re.Match]) -> str | None:
    for following in mentions:
        if following.start() >= end and re.fullmatch(
            r"\s+(?:of|under|in|from|according to)\s+(?:the\s+)?", query[end:following.start()]
        ):
            return act_name(following)
    prior = [match for match in mentions if match.end() <= start]
    if prior and not re.search(r"[;!?]|\.\s", query[prior[-1].end():start]):
        return act_name(prior[-1])
    acts = {act_name(match) for match in mentions}
    return next(iter(acts)) if len(acts) == 1 else None


def explicit_references(query: str) -> list[Reference]:
    mentions = list(ACT.finditer(query))
    references = []
    for match in ARTICLE.finditer(query):
        labels = [f"article {match[1]}"]
        if match[2]:
            labels.append(f"({match[2]})")
        references.append(Reference("".join(labels), associated_act(query, *match.span(), mentions)))
    for match in CLAUSE_REFERENCE.finditer(query):
        label = match.group().strip()
        if label.startswith("§"):
            label = f"annex i {label[1:].strip()}"
        # An annex heading alone can refer to several indexed subdivisions.
        if len(label.split()) > 2:
            references.append(Reference(label, associated_act(query, *match.span(), mentions)))
    return references
