"""Generate English EMC and low-voltage extracts from the pinned EU XHTML."""
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from build_machinery_corpus import DIRECTORY, annex_sections, classes, make_record, visible_text


VERSION = "2026-05-30"
CELLAR = "https://publications.europa.eu/resource/cellar"
SOURCES = {
    "2014/30/EU": {
        "scope_tag": "emc",
        "celex": "02014L0030-20260530",
        "xhtml_url": f"{CELLAR}/671d8a5c-5389-11f1-b3e2-01aa75ed71a1.0006.02/DOC_1",
        "eli_url": f"https://eur-lex.europa.eu/eli/dir/2014/30/{VERSION}/eng",
        "sha256": "c4feb3b4aa9b54158bc56c2f967361ca7aec1f34acae7d49f9cb077fde489ead",
    },
    "2014/35/EU": {
        "scope_tag": "lvd",
        "celex": "02014L0035-20260530",
        "xhtml_url": f"{CELLAR}/28a368e1-2d74-11f1-906d-01aa75ed71a1.0007.02/DOC_1",
        "eli_url": f"https://eur-lex.europa.eu/eli/dir/2014/35/{VERSION}/eng",
        "sha256": "1d2bb58cdbd766c0fd66f06c62efaf1c545d9ca1e503bc019a5a0b77067b6e48",
    },
}


def article(by_id, number):
    heading, subtitle, *nodes = by_id[f"art_{number}"]
    if visible_text(heading) != f"Article {number}" or "eli-title" not in classes(subtitle):
        raise ValueError(f"Unexpected article structure for Article {number}")
    return heading, visible_text(subtitle), nodes


def first_paragraph(nodes):
    preceding_number = visible_text(nodes[0][0])
    if preceding_number != "1.":
        raise ValueError("The first numbered paragraph was not found.")
    # Continuation subparagraphs are siblings following the numbered block.
    for index, node in enumerate(nodes[1:], 1):
        if len(node) and "no-parag" in classes(node[0]):
            if visible_text(node[0]) != "2.":
                raise ValueError("Unexpected second paragraph number.")
            return nodes[:index]
    raise ValueError("Could not find the end of paragraph 1.")


def emc_articles(by_id):
    for number in (2, 6):
        heading, title, nodes = article(by_id, number)
        yield f"Article {number}", title, heading, nodes, []

    heading, title, nodes = article(by_id, 3)
    first, second = nodes
    number, definitions = first
    intro, *items = definitions
    if visible_text(number) != "1." or visible_text(second[0]) != "2.":
        raise ValueError("The EMC definition paragraphs did not match the source.")
    first_seven = items[:7]
    if [visible_text(item[0]) for item in first_seven] != [f"({n})" for n in range(1, 8)]:
        raise ValueError("EMC definition point numbering changed.")

    # Preserve the paragraph number, introductory line and points in their source order.
    selected = ET.Element(first.tag, first.attrib)
    selected.append(number)
    inner = ET.SubElement(selected, definitions.tag, definitions.attrib)
    inner.extend([intro, *first_seven])
    yield "Article 3(1), points (1)–(7)", f"{title} (selected definitions)", heading, [selected], ["Article 3(1)"]
    yield "Article 3(2)", f"{title} (deemed apparatus)", heading, [second], ["Article 3"]

    heading, title, nodes = article(by_id, 19)
    yield "Article 19(1)", title, heading, first_paragraph(nodes), ["Article 19"]


def lvd_articles(by_id):
    for number in (1, 3, 27):
        heading, title, nodes = article(by_id, number)
        yield f"Article {number}", title, heading, nodes, []


def annex_i(by_id, expected_points):
    for headings, nodes in annex_sections(by_id["anx_I"]):
        if len(headings) != 2:
            continue
        heading = headings[-1][1]
        title = visible_text(heading)
        number = title.split()[0].rstrip(".")
        if number not in expected_points:
            raise ValueError(f"Unexpected Annex I point {number}")
        context = ["Annex I", visible_text(headings[0][1])]
        yield f"Annex I {number}", title, heading, nodes, context


def selected_clauses(by_id, scope_tag):
    if scope_tag == "emc":
        yield from emc_articles(by_id)
        yield from annex_i(by_id, ("1", "2"))
        return

    yield from lvd_articles(by_id)
    yield from annex_i(by_id, ("1", "2", "3"))
    sections = list(annex_sections(by_id["anx_II"]))
    (headings, nodes), = sections
    (_, heading), = headings
    yield "Annex II", visible_text(heading), heading, nodes, ["Annex II"]


def read_source(act_id, source):
    path = DIRECTORY / "sources" / f"{source['celex']}.en.xhtml"
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != source["sha256"]:
        raise ValueError(f"Source snapshot hash does not match {act_id}.")
    root = ET.fromstring(content)
    footnotes = {
        node[0].attrib["id"]: visible_text(node)
        for node in root.iter()
        if "footnote" in classes(node)
    }
    by_id = {node.attrib["id"]: node for node in root.iter() if "id" in node.attrib}
    return by_id, footnotes


def records_for(act_id, source):
    by_id, footnotes = read_source(act_id, source)
    for clause_id, title, heading, nodes, context in selected_clauses(by_id, source["scope_tag"]):
        record = make_record(
            clause_id,
            title,
            heading,
            nodes,
            context,
            footnotes,
            celex=source["celex"],
            version_date=VERSION,
            xhtml_url=source["xhtml_url"],
            eli_url=source["eli_url"],
        )
        record["act_id"] = act_id
        record["scope_tag"] = source["scope_tag"]
        yield record


def main():
    result = []
    for act_id, source in SOURCES.items():
        records = list(records_for(act_id, source))
        if len(records) != 7 or len({record["clause_id"] for record in records}) != 7:
            raise ValueError(f"Unexpected set of provisions for {act_id}.")
        result.extend(records)
    output = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in result)
    (DIRECTORY / "electrical-emc.jsonl").write_text(output, encoding="utf-8", newline="\n")
    print(f"Wrote {len(result)} provisions.")


if __name__ == "__main__":
    main()
