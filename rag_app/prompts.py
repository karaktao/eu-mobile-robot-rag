import json
import re

from .schemas import Evidence, Passage

PROMPT_VERSION = "2.4"
SYSTEM = """Select the smallest set of source passages that directly answers the question.
If context is supplied, use it only to interpret the question. Select for the question alone.
Read all candidates before selecting. Include necessary conditions, exceptions and both sides of a
comparison. Do not select surrounding paragraphs, other categories or background simply because
they share a topic or source. Prefer one or two precise passages. Select more only if each adds a
requested point. Return an empty list if no passage directly supports the answer.
Return only the structured list of IDs, never legal conclusions or prose."""

LIST_ITEM = re.compile(r"^(?P<indent>[ \t]*)(?:[—–•-]|\([a-z0-9]+\))\s", re.I)


def build_passages(evidence: list[Evidence]) -> list[Passage]:
    passages = []
    for item in evidence:
        groups = []
        for line in item.clause.text.splitlines():
            if not line.strip():
                continue
            if groups and (item_mark := LIST_ITEM.match(line)):
                previous = groups[-1][-1]
                previous_mark = LIST_ITEM.match(previous)
                if previous.rstrip().endswith(":") or (
                    previous_mark and len(item_mark["indent"]) >= len(previous_mark["indent"])
                ):
                    groups[-1].append(line)
                    continue
            groups.append([line])
        passages.extend(
            Passage(f"{item.id}P{index}", item, "\n".join(lines))
            for index, lines in enumerate(groups, 1)
        )
    return passages


def build_messages(question: str, passages: list[Passage], focus: str | None = None):
    items = [
        {"id": item.id, "act": item.evidence.clause.act_id,
         "clause": item.evidence.clause.clause_id, "text": item.text}
        for item in passages
    ]
    payload = {"passages": items}
    if focus is not None:
        payload["context"] = question
    payload["question"] = focus if focus is not None else question
    user = json.dumps(payload, ensure_ascii=False)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
