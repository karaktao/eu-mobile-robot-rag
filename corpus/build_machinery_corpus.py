"""Generate the Machinery Directive retrieval corpus from the pinned EU XHTML."""
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


DIRECTORY = Path(__file__).resolve().parent
CELEX = "02006L0042-20260530"
VERSION_DATE = "2026-05-30"
SOURCE = DIRECTORY / "sources" / f"{CELEX}.en.xhtml"
SHA256 = "c1413966b668b5a0d5fc96b4bea8125c4b04968bba7ee5257eb521a42d8a4960"
XHTML_URL = (
    "https://publications.europa.eu/resource/cellar/"
    "7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1"
)
ELI_URL = f"https://eur-lex.europa.eu/eli/dir/2006/42/{VERSION_DATE}/eng"
ARTICLES = (1, 2, 3, 5, 7, 12, 13, 16)
ANNEX_I = """
    1.1.1 1.1.2
    1.2.1 1.2.2 1.2.3 1.2.4.1 1.2.4.2 1.2.4.3 1.2.4.4 1.2.5 1.2.6
    1.3.1 1.3.7 1.3.8 1.3.8.1 1.3.8.2 1.3.9
    1.4.1 1.4.3 1.5.1 1.6.1 1.6.3
    1.7.1 1.7.1.2 1.7.2 1.7.3 1.7.4 1.7.4.1 1.7.4.2
    3 3.1.1 3.3 3.3.1 3.3.2 3.3.3 3.4.1 3.4.6 3.4.7
    3.5.1 3.6.1 3.6.2 3.6.3.1 3.6.3.2
""".split()
ANNEXES = {
    "II": {"1.A": "A", "1.B": "B", "2": "2"},
    "III": {},
    "IV": {},
    "VI": {},
    "VII": {"A": "A", "B": "B"},
    "VIII": {},
}


def tag(node):
    return node.tag.rsplit("}", 1)[-1]


def classes(node):
    return node.get("class", "").split()


def normalized(text):
    return " ".join(text.split())


def visible_text(node):
    return normalized("".join(node.itertext()))


def render_block(node):
    """Preserve paragraph order and indent nested grid-list entries."""
    node_classes = classes(node)
    if "modref" in node_classes or tag(node) in ("img", "hr"):
        return []
    if "grid-list" in node_classes:
        left, right = node
        label = visible_text(left)
        lines = render_block(right)
        if not lines:
            return [label] if label else []
        return [f"{label} {lines[0]}".strip(), *("  " + line for line in lines[1:])]

    if not any(tag(child) in ("p", "div") for child in node):
        line = visible_text(node)
        return [line] if line else []

    # Numbered article paragraphs often use an inline span before block children.
    lines = []
    pending = node.text or ""
    for child in node:
        if tag(child) in ("p", "div"):
            child_lines = render_block(child)
            if child_lines:
                prefix = normalized(pending)
                if prefix:
                    child_lines[0] = f"{prefix} {child_lines[0]}"
                lines.extend(child_lines)
                pending = ""
        else:
            pending += "".join(child.itertext())
        pending += child.tail or ""
    if normalized(pending):
        lines.append(normalized(pending))
    return lines


def heading_level(node):
    for class_name in classes(node):
        if class_name.startswith("title-gr-seq-level-"):
            return int(class_name.rsplit("-", 1)[-1])
    return None


def annex_sections(container):
    """Yield each heading, its parents, and its own text up to the next heading."""
    headings = []
    body = []
    for node in container:
        level = heading_level(node)
        if level is None:
            body.append(node)
            continue
        if headings:
            yield headings, body
        headings = [
            (depth, parent) for depth, parent in headings
            if depth < level and visible_text(parent) != "GENERAL PRINCIPLES"
        ]
        headings.append((level, node))
        body = []
    if headings:
        yield headings, body


def make_record(
    clause_id,
    title,
    anchor_node,
    nodes,
    context,
    footnotes,
    *,
    celex=CELEX,
    version_date=VERSION_DATE,
    xhtml_url=XHTML_URL,
    eli_url=ELI_URL,
):
    body = "\n".join(line for node in nodes for line in render_block(node))
    if not body:
        raise ValueError(f"No text for {clause_id}")
    anchor = anchor_node.attrib["id"]
    refs = dict.fromkeys(
        link.attrib["href"][1:]
        for node in nodes
        for link in node.iter()
        if tag(link) == "a" and re.fullmatch(r"#E\d+", link.get("href", ""))
    )
    record = {
        "clause_id": clause_id,
        "title": title,
        "context": context,
        "text": body,
        "celex": celex,
        "language": "en",
        "version_date": version_date,
        "source_url": f"{xhtml_url}#{anchor}",
        "eur_lex_url": eli_url,
        "source_snapshot": f"sources/{celex}.en.xhtml",
    }
    if refs:
        record["footnotes"] = [
            {"text": footnotes[ref], "source_url": f"{xhtml_url}#{ref}"} for ref in refs
        ]
    return record


def records(root):
    by_id = {node.attrib["id"]: node for node in root.iter() if "id" in node.attrib}
    footnotes = {
        node[0].attrib["id"]: visible_text(node)
        for node in root.iter()
        if "footnote" in classes(node)
    }
    for number in ARTICLES:
        container = by_id[f"art_{number}"]
        heading, subtitle, *nodes = container
        assert visible_text(heading) == f"Article {number}"
        yield make_record(f"Article {number}", visible_text(subtitle), heading, nodes, [], footnotes)

    annex = by_id["anx_I"]
    for headings, nodes in annex_sections(annex):
        title = visible_text(headings[-1][1])
        code = title.split()[0].rstrip(".")
        if title == "GENERAL PRINCIPLES":
            code = "General Principles"
        if code == "General Principles" or code in ANNEX_I:
            context = ["Annex I", *(visible_text(node) for _, node in headings[:-1])]
            yield make_record(f"Annex I {code}", title, headings[-1][1], nodes, context, footnotes)

    for annex_number, selection in ANNEXES.items():
        annex = by_id[f"anx_{annex_number}"]
        label = f"Annex {annex_number}"
        if not selection:
            heading = next(node for node in annex if "title-annex-2" in classes(node))
            nodes = list(annex)[list(annex).index(heading) + 1 :]
            yield make_record(label, visible_text(heading), heading, nodes, [label], footnotes)
            continue
        for headings, nodes in annex_sections(annex):
            title = visible_text(headings[-1][1])
            code = title.split()[0].rstrip(".")
            for clause, wanted in selection.items():
                if code == wanted:
                    context = [label, *(visible_text(node) for _, node in headings[:-1])]
                    yield make_record(f"{label} {clause}", title, headings[-1][1], nodes, context, footnotes)


def main():
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA256:
        raise ValueError("Source snapshot hash does not match the pinned publication.")
    result = list(records(ET.fromstring(source)))
    expected = {*(f"Article {number}" for number in ARTICLES), "Annex I General Principles"}
    expected.update(f"Annex I {code}" for code in ANNEX_I)
    for annex, selection in ANNEXES.items():
        if selection:
            expected.update(f"Annex {annex} {code}" for code in selection)
        else:
            expected.add(f"Annex {annex}")
    if len(result) != len(expected) or {row["clause_id"] for row in result} != expected:
        raise ValueError("Missing or duplicate clause in parsed corpus.")
    output = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in result)
    (DIRECTORY / "machinery-directive.jsonl").write_text(output, encoding="utf-8", newline="\n")
    print(f"Wrote {len(result)} provisions.")


if __name__ == "__main__":
    main()
