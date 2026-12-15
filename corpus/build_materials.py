"""Prepare local source files and retrieval records from the standards archive."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

import fitz

from build_machinery_corpus import annex_sections, render_block, visible_text


CORPUS = Path(__file__).resolve().parent
LOCAL = CORPUS / ".local"
REGULATION = CORPUS / "sources/02023R1230-20260727.en.xhtml"
REGULATION_URL = (
    "https://publications.europa.eu/resource/cellar/"
    "4dffb5bc-9090-11f1-9262-01aa75ed71a1.0007.02/DOC_1"
)

# Map archive filenames to stable IDs independent of filename encoding.
DOCUMENTS = {
    "ISO TR 22100": ("iso-tr-22100-5-2021", "ISO/TR 22100-5:2021", "report", "en", False),
    "中文版ISO": ("iso-iec-tr-5469-2024-zh", "ISO/IEC TR 5469:2024", "translation", "zh", False),
    "EN 50742": ("en-50742-2026", "EN 50742:2026", "standard", "en", True),
    "EN ISO 10218-1": ("en-iso-10218-1-2025", "EN ISO 10218-1:2025", "standard", "en", False),
    "ISO 3691-4": ("iso-3691-4-2023", "ISO 3691-4:2023", "standard", "en", True),
    "IEC 62443-4-2": ("iec-62443-4-2-2019", "IEC 62443-4-2:2019", "standard", "en-fr", True),
    "EN ISO 10218-2": ("en-iso-10218-2-2025", "EN ISO 10218-2:2025", "standard", "en", False),
    "IEC 62443-3-2": ("iec-62443-3-2-2020", "IEC 62443-3-2:2020", "standard", "en-fr", False),
    "GB-T15706": ("gb-t-15706-2012", "GB/T 15706-2012", "standard", "zh", True),
    "新旧版机械指令变化对照": ("machinery-annex-comparison-2023", "机械法规附件对照（2023-02-22）", "commentary", "en", False),
    "功能安全培训.pdf": ("sgs-functional-safety-training", "SGS 功能安全培训", "training", "zh", False),
    "13849培训2": ("intertek-13849-training", "Intertek EN ISO 13849-1:2015 培训", "training", "zh", False),
    "欧盟机械指令最新版": ("eu-2023-1230-20260727", "Regulation (EU) 2023/1230", "regulation", "en", False),
    "皮尔磁资料": ("quicktron-logistics-robot-slides", "Quicktron 智能物流机器人发展新趋势", "slides", "zh", True),
    "功能安全培训2": ("intertek-functional-safety-training", "Intertek 功能安全培训", "training", "zh", False),
    "IEC 62619": ("iec-62619-2022", "IEC 62619:2022", "standard", "en-fr", False),
}
WATERMARK = re.compile(r"Accessed by account:|University of Michigan\s*\|\s*Date:|\|\s*IP address:", re.I)
HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,3}){0,5})[ \t]+([^\W\d].{2,110})$")
ANNEX_HEADING = re.compile(r"^(?:Annex\s+([A-Z]{1,2})\b|附录\s*([A-Z])\b)", re.I)
ANNEX_NUMBER = re.compile(r"^\d+(?:\.\d+)*\.?\s")
HEADING_FONTS = {
    "en-iso-10218-1-2025": {"MYFONT899", "MYFONT971"},
    "en-iso-10218-2-2025": {"MYFONT51", "MYFONT4506"},
    "iec-62443-3-2-2020": {"MYFONT1531"},
}
OCR_ROTATIONS = {
    "iso-3691-4-2023": dict.fromkeys((49, 50, 51, 53, 54), 90),
    "en-50742-2026": dict.fromkeys(range(44, 62), 90),
    "intertek-13849-training": {37: 90},
}
SHORT_SLIDES = {"intertek-13849-training": {3, 9, 16, 40}}
LICENSED_PDFS = {
    "iso-13849-1-2023": ("ISO 13849-1:2023", "standard"),
    "iso-12100-2010": ("ISO 12100:2010", "standard"),
    "iso-iec-tr-5469-2024-en": ("ISO/IEC TR 5469:2024", "report"),
}
CONTENTS = re.compile(r"(?im)^\s*(?:table of contents|contents|sommaire|目\s*次)\s*$")
BIBLIOGRAPHY = re.compile(r"(?im)^\s*(?:bibliography|bibliographie|参考文献)\s*$")
EMAIL = re.compile(r"[\w.%+-]+@[\w.-]+\.[a-z]{2,}", re.I)
CONTACT = re.compile(r"(?i)\b(?:tel(?:ephone)?\.?|mobile|phone|fax)\s*[:：.]\s*\+?[\d ().-]{6,}")
ISO_3691_REVIEWED_SOURCE = "982db98d0a78f962cbf040f97ee28fc27c032ea76769e8da6c592404b442e16a"
ISO_3691_REVIEWED_OCR = {
    21: "92c53100f02c3455ef542894ec2122943f7840d969760a786439ab2be966dee6",
    26: "cb511957f6eb7c242c76f7ce5856ca7a6be877d76838abe1d71f5df65c4f588f",
    27: "49eb4f01e13d048b2c8fb71f72b2e2cc311f98a7f5b09ea59a59948752d017c3",
    28: "ba49254cad63828bf01186bbb0b4b5db724b2956645db89d31913e05d793a1fb",
    29: "eda12f33f3625e27472273a2367e68b245a647634eedf96fa1aeece40c060abf",
    37: "9e85f0c752acb4eba67becb3b003c70c2e77d981192cd7bdfc66f5072ee12fa2",
    38: "45917cfc754a946cedb4e5b5b2a531975d5cb65ddd68237526ceec2d9dccc7da",
    23: "c75f751b1a1d11aa0b3c5f6b72a97bfbd06641d85d8f4e9318841e36ab184afa",
    24: "7ddec0517437c11cb160f80cb9b4cc2f98201b955401ca3417172c205da67a58",
    25: "c6e63a2931023d8c5d7d6f1141cc2ce21f3f1f03da68f08188eef1d51294e176",
}


def extract_archive(archive):
    with zipfile.ZipFile(archive) as source:
        members = {}
        for info in source.infolist():
            path = PurePosixPath(info.filename)
            if "__MACOSX" in path.parts or path.suffix.lower() != ".pdf":
                continue
            name = info.filename if info.flag_bits & 2048 else info.filename.encode("cp437").decode("utf8")
            basename = " ".join(PurePosixPath(name).name.split())
            prefix = next((key for key in DOCUMENTS if basename.startswith(key)), None)
            if prefix is None or prefix in members:
                raise ValueError(f"Unknown or duplicate PDF: {name}")
            members[prefix] = (name, info)

        if members.keys() != DOCUMENTS.keys():
            raise ValueError(f"Missing PDFs: {DOCUMENTS.keys() - members.keys()}")
        for prefix, (name, info) in members.items():
            doc_id, designation, kind, language, force_ocr = DOCUMENTS[prefix]
            relative = Path(".local/originals") / f"{doc_id}.pdf"
            target = CORPUS / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".tmp")
            with source.open(info) as raw, temporary.open("wb") as out:
                shutil.copyfileobj(raw, out)
            temporary.replace(target)
            with target.open("rb") as raw:
                digest = hashlib.file_digest(raw, "sha256").hexdigest()
            yield {
                "document_id": doc_id, "designation": designation, "source_type": kind,
                "language": language, "archive_member": name, "original_path": relative.as_posix(),
                "version": "2026-07-27" if kind == "regulation" else next(
                    iter(re.findall(r"(?:19|20)\d{2}(?:-\d{2}-\d{2})?", designation)), None
                ),
                "sha256": digest, "force_ocr": force_ocr,
            }


def recognize(page, language, rotation, *, layout=False):
    from PIL import Image
    import winocr

    scale = min(2.5, 3800 / max(page.rect.width, page.rect.height))
    pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale).prerotate(rotation), alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    result = winocr.recognize_pil_sync(image, "zh-Hans" if language == "zh" else "en")
    if layout:
        return {
            "width": pixmap.width, "height": pixmap.height, "rotation": rotation,
            "lines": result["lines"],
        }
    return "\n".join(line["text"] for line in result["lines"])


def rotated_tables(page, layout):
    """Map OCR word centers back to the grid drawn in the source PDF."""
    scale = min(2.5, 3800 / max(page.rect.width, page.rect.height))
    transform = fitz.Matrix(scale, scale).prerotate(layout["rotation"])
    origin = (page.rect * transform).irect
    words = []
    for line in layout["lines"]:
        for word in line["words"]:
            rect = word["bounding_rect"]
            x = rect["x"] + rect["width"] / 2
            y = rect["y"] + rect["height"] / 2
            words.append((fitz.Point(x, y), word["text"]))
    for table in page.find_tables().tables:
        cells = []
        for cell in table.cells:
            bounds = fitz.Rect(cell) * transform
            box = fitz.Rect(bounds.x0 - origin.x0, bounds.y0 - origin.y0, bounds.x1 - origin.x0, bounds.y1 - origin.y0)
            content = " ".join(text for point, text in words if point in box)
            cells.append((box, content))
        if not cells:
            continue
        x_edges = table_edges(edge for box, _ in cells for edge in (box.x0, box.x1))
        y_edges = table_edges(edge for box, _ in cells for edge in (box.y0, box.y1))
        rows = [[""] * (len(x_edges) - 1) for _ in range(len(y_edges) - 1)]
        geometry = []
        for box, content in cells:
            col = min(range(len(x_edges)), key=lambda i: abs(x_edges[i] - box.x0))
            right = min(range(len(x_edges)), key=lambda i: abs(x_edges[i] - box.x1))
            row = min(range(len(y_edges)), key=lambda i: abs(y_edges[i] - box.y0))
            bottom = min(range(len(y_edges)), key=lambda i: abs(y_edges[i] - box.y1))
            rows[row][col] = content
            geometry.append({
                "row": row, "column": col, "row_span": bottom - row, "column_span": right - col,
                "bbox": list(box), "text": content,
            })
        yield {"rows": rows, "cells": geometry}


def table_edges(edges):
    unique = []
    for edge in sorted(edges):
        if not unique or edge - unique[-1] >= 3:
            unique.append(edge)
    return unique


def local_licensed_sources():
    for doc_id, (designation, kind) in LICENSED_PDFS.items():
        relative = Path(".local/licensed") / f"{doc_id}.pdf"
        path = CORPUS / relative
        if not path.is_file():
            continue
        with path.open("rb") as raw:
            digest = hashlib.file_digest(raw, "sha256").hexdigest()
        yield {
            "document_id": doc_id, "designation": designation, "source_type": kind,
            "language": "en", "original_path": relative.as_posix(), "version": designation.rsplit(":", 1)[1],
            "sha256": digest, "force_ocr": False,
        }


def native_blocks(page, remove_watermark, heading_fonts):
    for block in page.get_text("dict", sort=True)["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            spans = line["spans"]
            content = "".join(span["text"] for span in spans).strip()
            if remove_watermark and (
                line["bbox"][1] >= page.rect.height - 25 or WATERMARK.search(content)
            ):
                continue
            if content:
                bold = any(span["flags"] & 16 or span["font"] in heading_fonts for span in spans)
                yield content, bold


def usable(text):
    return (
        sum(char.isalpha() for char in text) >= 20
        and (text.count("?") + text.count("\ufffd")) < max(4, len(text) * 0.06)
    )


def page_sections(lines, current, method, use_headings):
    title, clause = current
    content = []
    for line, bold in lines:
        match = HEADING.fullmatch(line) if use_headings else None
        annex = ANNEX_HEADING.match(line) if use_headings else None
        eligible = bold or (
            method == "ocr" and match and "." in match[1] and not line.endswith((".", ":", ";"))
        )
        if (eligible and (match or annex)) and not re.search(r"\.{3}|\s\d+\s*$", line):
            if content:
                yield (title, clause), content
            title = line
            clause = match[1] if match else f"Annex {annex[1] or annex[2]}"
            content = []
        content.append(line)
    if content:
        yield (title, clause), content


def chunks(lines, limit=3800):
    current = []
    count = 0
    for line in lines:
        pieces = re.findall(r".{1,%d}(?:\s+|$)|.{1,%d}" % (limit, limit), line)
        for piece in pieces:
            if current and count + len(piece) + 1 > limit:
                yield "\n".join(current)
                current = []
                count = 0
            current.append(piece.strip())
            count += len(piece) + 1
    if current:
        yield "\n".join(current)


def pdf_records(doc, pdf):
    path = doc["original_path"]
    fallback = (doc["designation"], None)
    remove_watermark = doc["document_id"] == "en-iso-10218-2-2025"
    heading_fonts = HEADING_FONTS.get(doc["document_id"], ())
    rotations = OCR_ROTATIONS.get(doc["document_id"], {})
    for page in pdf:
        number = page.number + 1
        lines = list(native_blocks(page, remove_watermark, heading_fonts))
        text = "\n".join(line for line, _ in lines)
        method = "native"
        layout_path = None
        tables = []
        if doc["force_ocr"] or not usable(text):
            method = "ocr"
            rotation = rotations.get(number, 0)
            cache_name = f"{number}-rot{rotation}.txt" if rotation else f"{number}.txt"
            cache = LOCAL / "ocr-windows" / doc["sha256"] / cache_name
            cache.parent.mkdir(parents=True, exist_ok=True)
            if not cache.exists():
                pending = cache.with_suffix(".tmp")
                pending.write_text(recognize(page, doc["language"], rotation), encoding="utf-8")
                pending.replace(cache)
            if rotation and doc["document_id"] in {"en-50742-2026", "iso-3691-4-2023"}:
                layout_file = cache.with_suffix(".json")
                if not layout_file.exists():
                    layout_data = recognize(page, doc["language"], rotation, layout=True)
                    write_records(layout_file, [layout_data])
                layout_path = layout_file.relative_to(CORPUS).as_posix()
                layout_data = json.loads(layout_file.read_text(encoding="utf-8"))
                tables = list(rotated_tables(page, layout_data))
            ocr_lines = cache.read_text(encoding="utf-8").splitlines()
            lines = [(line, False) for line in ocr_lines if not (remove_watermark and WATERMARK.search(line))]
            text = "\n".join(line for line, _ in lines)
            if tables:
                # The original OCR coordinates remain available for independent checking.
                lines = [("[Table transcribed by cell. Verify against the original PDF.]", False)]
                lines.extend((" | ".join(row), False) for table in tables for row in table["rows"])
                text = "\n".join(line for line, _ in lines)
            if number % 20 == 0:
                print(f"{doc['document_id']}: OCR page {number}/{len(pdf)}", flush=True)

        if not usable(text) and not (number in SHORT_SLIDES.get(doc["document_id"], ()) and text):
            yield None, number, method
            continue
        # A heading detected on one page cannot label a different page.
        opening = "\n".join(line for line, _ in lines[:16])
        archive = (
            CONTENTS.search(opening)
            or BIBLIOGRAPHY.search(opening)
            or (doc["sha256"] == ISO_3691_REVIEWED_SOURCE and number in {4, 79, 81})
            or (doc["source_type"] in {"standard", "report"} and re.search(
                r"(?im)^\s*(?:(?:European )?foreword\s*$|copyright protected document|price based on \d+ pages)",
                opening,
            ))
            or len(re.findall(r"\.{4,}", text)) >= 5
            or (number <= 2 and bool(re.search(r"copyright protected|all rights reserved|international standard|european standard", text, re.I)))
        )
        if doc["source_type"] in {"training", "slides"}:
            lines = [
                (CONTACT.sub("", EMAIL.sub("", line)).strip(), bold)
                for line, bold in lines
                if CONTACT.sub("", EMAIL.sub("", line)).strip()
            ]
        part = 0
        sections = page_sections(lines, fallback, method, doc["source_type"] == "standard" and not archive)
        for (heading, clause), content in sections:
            for block in chunks(content):
                part += 1
                yield {
                    "record_id": f"{doc['document_id']}:p{number}:{part}",
                    "document_id": doc["document_id"], "title": heading,
                    "source_type": doc["source_type"], "language": doc["language"],
                    "designation": doc["designation"], "version": doc["version"], "pdf_page": number,
                    "clause_id": None,
                    "clause_hint": clause,
                    "source_snapshot": path, "text": block,
                    "extraction_method": method,
                    "retrieval_role": "archive" if archive else "reference",
                    "layout_path": layout_path,
                    "table_rows": [table["rows"] for table in tables] or None,
                    "table_layout": [table["cells"] for table in tables] or None,
                    "ocr_rotation": rotations.get(number) if method == "ocr" else None,
                    "review_status": "pending" if method == "ocr" or doc["source_type"] == "translation" else "extracted",
                }, number, method


def legal_sections(node, label):
    anchor = node.get("id")
    if label.startswith("Article") or anchor == "fnp_1":
        title = next((visible_text(child) for child in node if child.get("class") == "eli-title"), label)
        yield anchor, label, title, [node]
        return
    sections = list(annex_sections(node))
    if not sections:
        yield anchor, label, label, [node]
        return
    before_first_heading = list(node)[:list(node).index(sections[0][0][-1][1])]
    if any(render_block(child) for child in before_first_heading):
        yield anchor, label, label, before_first_heading
    for headings, body in sections:
        heading = headings[-1][1]
        title = visible_text(heading)
        match = ANNEX_NUMBER.match(title)
        clause = f"{label} {match[0].strip().rstrip('.')}" if match else label
        yield heading.get("id", anchor), clause, title, [heading, *body]


def regulation_records(doc):
    root = ET.parse(REGULATION).getroot()
    for node in root.iter():
        anchor = node.get("id", "")
        match = re.fullmatch(r"art_(\d+[a-z]?)|anx_([IVX]+)", anchor)
        if not match and anchor != "fnp_1":
            continue
        label = "Final provision" if match is None else f"Article {match[1]}" if match[1] else f"Annex {match[2]}"
        for section_anchor, clause, title, blocks in legal_sections(node, label):
            for index, block in enumerate(chunks(line for element in blocks for line in render_block(element)), 1):
                yield {
                    "record_id": f"{doc['document_id']}:{section_anchor}:{index}",
                    "document_id": doc["document_id"], "designation": doc["designation"],
                    "source_type": "regulation", "language": "en", "version": doc["version"],
                    "celex": "02023R1230-20260727", "title": title, "clause_id": clause,
                    "text": block, "source_snapshot": REGULATION.relative_to(CORPUS).as_posix(),
                    "source_url": f"{REGULATION_URL}#{section_anchor}",
                    "extraction_method": "xhtml", "review_status": "extracted", "retrieval_role": "evidence",
                }


def write_records(path, records):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def reviewed_iso_3691_records(doc):
    if doc["sha256"] != ISO_3691_REVIEWED_SOURCE:
        return
    cache = LOCAL / "ocr-windows" / doc["sha256"]
    pages = {n: (cache / f"{n}.txt").read_text(encoding="utf-8") for n in ISO_3691_REVIEWED_OCR}
    if any(hashlib.sha256(text.encode()).hexdigest() != ISO_3691_REVIEWED_OCR[n] for n, text in pages.items()):
        print("ISO 3691-4 pilot OCR changed. Retaining reference-only status.", flush=True)
        return
    stop = pages[23].split("4.8.1 Emergency stop\n", 1)[1].split("\n18\n", 1)[0]
    stop = stop.replace("Table 3 item", "Table 3, item")
    stop = re.sub(
        r"\n(?=When the|To avoid|The emergency|If the truck|However,|The safety-related)", "\n\n", stop
    )
    detection = pages[24].split("4.8.2.1 Detection of persons in the intended path in automatic mode\n", 1)[1]
    detection = detection.split("\nO ISO", 1)[0].replace("\na)\nb)\nc)\nd)\n", "\na) ")
    detection = detection.replace("\nPersonnel detection means", "\nb) Personnel detection means", 1)
    detection = detection.replace("\nPersonnel detection means shall be so", "\nc) Personnel detection means shall be so")
    detection = detection.replace("\nWhen the truck", "\nd) When the truck")
    detection = detection.replace("Table 3 items", "Table 3, items").replace("conform to 52", "conform to 5.2")
    detection = detection.replace("values of 52", "values of 5.2").replace("5.2 Test B", "5.2, Test B")
    continued = pages[25].split("\n4.8.2.2 ", 1)[0].removeprefix("ISO\ne)\n")
    continued = continued.replace("A.I", "A.1").replace("\nIn the direction(s)", "\ne) In the direction(s)")
    continued = continued.replace('"automatic restart permitted"', '“automatic restart permitted”')
    continued = continued.replace("\nan additional stop command", "\n— an additional stop command")
    continued = continued.replace("\nthe actuation means", "\n— the actuation means")
    def section_text(n, start, end):
        return pages[n].split(start, 1)[1].split(end, 1)[0].strip()

    def relabel(raw, labels, starts):
        raw = re.sub(r"(?m)^[a-i1-3]\)\n", "", raw)
        for label, start in zip(labels, starts, strict=True):
            raw = raw.replace("\n" + start, f"\n{label}) {start}", 1)
        return raw

    braking = relabel(section_text(21, "4.2 Braking system", "4.3 Speed"), "abcd",
                      ["operate on", "activate automatically", "stop the truck", "maintain the truck"])
    speed = section_text(21, "4.3 Speed control", "4.4 Automatic").replace("according to 42.", "according to 4.7.")
    hazard = section_text(25, "is not fully applicable", "4.8.2.3 Muting").replace("A.I", "A.1")
    hazard = re.sub(r"A\.1\s+and for", "A.1 and A.2 for", hazard)
    hazard = relabel(hazard, ["a", "b", "ii"], ["if there is an", "if there is no", "if the personnel"])
    modes = section_text(26, "4.9 Modes of operation", "\nO ISO")
    modes = modes.replace("See 4.9.3 for", "NOTE 1 See 4.9.3 for").replace("\nNOTE 1\nSee", "\nNOTE 2 See").removesuffix("\nNOTE 2")
    automatic = section_text(27, "ISO\n", "\nO ISO").replace("\n22\n", "\n")
    automatic = relabel(automatic, "abcdefgabc", [
        "the truck shall stand", "controls shall", "when manual", "the manual controls",
        "where the operator", "the translation", "the restart", "the truck shall stop",
        "the person/rider", "means shall be provided",
    ])
    manual = relabel("\n" + section_text(28, "ISO\n", "\nO ISO"), "defghiabcdefabcd", [
        "when the rider is in", "stopping means", "rider's designated", "means shall be provided",
        "when the rider is no", "rider position", "manual controls shall be of", "manual controls shall be located",
        "release of", "the operator leaving", "the manual controls", "personnel detection means may",
        "for travel", "automatic operation", "return of", "moving the tiller",
    ])
    maintenance = relabel(section_text(29, "4.9.4 Maintenance mode", "4.10 Trucks"), "abcd123e", [
        "manual controls shall be of", "manual controls shall be located", "personnel detection means",
        "restrictions or", "an additional mode", "restrictions to", "the maintenance mode", "deactivation of",
    ])
    tests = section_text(37, "5.2 Tests for detection of persons", "\n32\n").removesuffix(" The")
    final = "The " + section_text(38, "ISO\n", "\nNOTE").replace("\nFor Tests", "\nNOTE For Tests")
    for page, section, title, raw in (
        (21, "4.2", "Braking system", braking),
        (21, "4.3", "Speed control", speed),
        (25, "4.8.2.2", "Measures in cases where 4.8.2.1 is not fully applicable", hazard),
        (25, "4.8.2.3", "Muting of the personnel detection means", section_text(25, "4.8.2.3 Muting of the personnel detection means", "4.8.2.4 Override")),
        (25, "4.8.2.4", "Override of the personnel detection means", section_text(25, "4.8.2.4 Override of the personnel detection means", "\n20\n")),
        (26, "4.8.2.4", "Override (continued)", section_text(26, "ISO\n", "4.8.2.5 Deactivation")),
        (26, "4.8.2.5", "Deactivation of the personnel detection means", section_text(26, "4.8.2.5 Deactivation of the personnel detection means", "4.8.2.6 Selection")),
        (26, "4.8.2.6", "Selection of the active detection fields", section_text(26, "4.8.2.6 Selection of the active detection fields", "4.9 Modes")),
        (26, "4.9", "Modes of operation", modes),
        (27, "4.9", "Automatic mode", automatic),
        (28, "4.9", "Rider (continued) and manual mode", manual),
        (29, "4.9", "4.9.4 Maintenance mode", "4.9.4 Maintenance mode\n" + maintenance),
        (37, "5.2", "Tests for detection of persons", tests),
        (38, "5.2", "Test B (continued) – see original for Figure 4", final),
        (23, "4.8.1", "Emergency stop", stop),
        (24, "4.8.2.1", "Detection of persons in the intended path in automatic mode", detection),
        (25, "4.8.2.1", "Detection of persons in the intended path in automatic mode (continued)", continued),
    ):
        # Merge OCR line wrapping while retaining clauses and list entries.
        raw = re.sub(r"Table 3\s+item", "Table 3, item", raw)
        text = re.sub(r"-\n(?=\w)", "-", raw)
        text = re.sub(r"\n(?!\n|[a-i1-3]\) |i{1,3}\) |— |NOTE |4\.[39]\.\d|Test [AB]\n)(?<!\n\n)", " ", text)
        yield {
            "record_id": f"{doc['document_id']}:reviewed:{section}:p{page}",
            "document_id": doc["document_id"], "title": title, "clause_id": section,
            "source_type": "standard", "language": doc["language"], "designation": doc["designation"],
            "version": doc["version"], "pdf_page": page, "source_snapshot": doc["original_path"],
            "source_sha256": doc["sha256"],
            "text": text.strip(), "extraction_method": "ocr", "retrieval_role": "reviewed_standard",
            "review_status": "reviewed",
        }


def process(doc):
    records = []
    missing = []
    ocr_pages = set()
    with fitz.open(CORPUS / doc["original_path"]) as pdf:
        doc["pdf_pages"] = len(pdf)
        if doc["source_type"] == "regulation":
            records = list(regulation_records(doc))
        else:
            for record, number, method in pdf_records(doc, pdf):
                if method == "ocr":
                    ocr_pages.add(number)
                if record is None:
                    missing.append(number)
                else:
                    records.append(record)
    if doc["document_id"] == "iso-3691-4-2023":
        records.extend(reviewed_iso_3691_records(doc))
    seen = set()
    duplicates = 0
    for row in records:
        fingerprint = " ".join(row["text"].casefold().split())
        if row["retrieval_role"] == "reference" and fingerprint in seen:
            row["retrieval_role"] = "archive"
            duplicates += 1
        if row["retrieval_role"] == "reference":
            seen.add(fingerprint)
    doc.update(
        records=len(records), no_usable_text_pages=missing, ocr_page_count=len(ocr_pages),
        pending_review_records=sum(row["review_status"] == "pending" for row in records),
        archive_records=sum(row["retrieval_role"] == "archive" for row in records),
        duplicate_archive_records=duplicates,
    )
    write_records(LOCAL / "records" / f"{doc['document_id']}.jsonl", records)
    print(f"{doc['document_id']}: {len(records)} records from {doc['pdf_pages']} PDF pages", flush=True)
    doc["status"] = "prepared"
    return doc, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=CORPUS.parent / "标准资料包.zip")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    sys.path.append(str(LOCAL / "winocr"))
    (LOCAL / "records").mkdir(parents=True, exist_ok=True)
    (LOCAL / "licensed").mkdir(exist_ok=True)
    docs = [*extract_archive(args.archive), *local_licensed_sources()]
    for doc in docs:
        doc["status"] = "extracted"
    write_records(LOCAL / "manifest.jsonl", docs)
    docs.sort(key=lambda doc: (not doc["force_ocr"], -(CORPUS / doc["original_path"]).stat().st_size))
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(process, docs))
    write_records(LOCAL / "materials.jsonl", (row for _, records in results for row in records))
    write_records(LOCAL / "manifest.jsonl", (doc for doc, _ in results))
    print(f"Prepared {len(docs)} PDFs and {sum(len(records) for _, records in results)} records.", flush=True)


if __name__ == "__main__":
    main()
