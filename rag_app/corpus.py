import hashlib
import json

from .config import ROOT, Profile
from .references import ACT, act_name
from .schemas import Clause
from .review_hashes import SOURCE_HASHES, TEXT_HASHES

CORPUS = ROOT / "corpus"
FILES = {
    "machinery": ("machinery-directive.jsonl",),
    "extended": ("machinery-directive.jsonl", "electrical-emc.jsonl"),
}
FILES["full"] = (*FILES["extended"], ".local/materials.jsonl")


# Physical English body pages, pinned to the supplied bilingual editions.
ENGLISH_BODY = {
    "6a383274b7df8d5a0090c56cf4e461a94ea08f3c842bcfa5e737fb5708a01ca0": range(16, 95),
    "3a38bfbd1f2548d6ce89324b5e5f092c9ab59e43915e6dc71c3efb7b73bdde35": range(9, 34),
    "dca348b60741c2dee0e50e4a7366dc188a1ea3bc9935dc846c6b328d1d28a573": range(8, 39),
}


def eligible_language(row):
    return row["language"] == "en" or (
        row["language"] == "en-fr"
        and row.get("pdf_page") in ENGLISH_BODY.get(row.get("source_sha256"), ())
    )


def material_row(row):
    kind = row["source_type"]
    designation = row["designation"]
    match = ACT.fullmatch(designation) if kind in {"standard", "report", "translation"} else None
    act_id = "2023/1230" if kind == "regulation" else act_name(match) if match else designation
    return {
        **row, "act_id": act_id, "scope_tag": kind, "context": [designation],
        "version_date": row["version"] if kind == "regulation" else None,
        "clause_id": row["clause_id"] or f"PDF p. {row['pdf_page']}",
    }


def load_corpus(profile: Profile) -> list[Clause]:
    records = {}
    source_hashes = {}
    for filename in FILES[profile]:
        path = CORPUS / filename
        if filename.startswith(".local/") and not path.is_file():
            raise ValueError("The local materials corpus is missing. Run python -X utf8 corpus/build_materials.py.")
        with path.open(encoding="utf-8") as source:
            for number, line in enumerate(source, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    if filename.startswith(".local/"):
                        if row["language"] == "en-fr":
                            pdf_path = (CORPUS / row["source_snapshot"]).resolve()
                            if not pdf_path.is_relative_to(CORPUS) or not pdf_path.is_file():
                                raise ValueError("Invalid bilingual source path")
                            if pdf_path not in source_hashes:
                                with pdf_path.open("rb") as pdf:
                                    source_hashes[pdf_path] = hashlib.file_digest(pdf, "sha256").hexdigest()
                            row["source_sha256"] = source_hashes[pdf_path]
                        if row["retrieval_role"] == "archive" or not eligible_language(row):
                            continue
                        if row["document_id"] == "machinery-annex-comparison-2023":
                            row["designation"] = "Machinery annex comparison (2023-02-22)"
                            row["title"] = row["designation"]
                        row = material_row(row)
                    if filename == "machinery-directive.jsonl":
                        row.setdefault("act_id", "2006/42/EC")
                        row.setdefault("scope_tag", "machinery")
                    clause = Clause.model_validate(row)
                    snapshot = (CORPUS / clause.source_snapshot).resolve()
                    if not snapshot.is_relative_to(CORPUS) or not snapshot.is_file():
                        raise ValueError("Local source snapshot is missing or outside corpus/.")
                    if clause.retrieval_role == "reviewed_standard":
                        if snapshot not in source_hashes:
                            with snapshot.open("rb") as pdf:
                                source_hashes[snapshot] = hashlib.file_digest(pdf, "sha256").hexdigest()
                        expected_id = f"{row.get('document_id')}:reviewed:{clause.clause_id}:p{clause.pdf_page}"
                        if (source_hashes[snapshot] != row.get("source_sha256")
                                or source_hashes[snapshot] != SOURCE_HASHES.get(clause.act_id)
                                or clause.record_id != expected_id
                                or hashlib.sha256(clause.text.encode()).hexdigest() != TEXT_HASHES.get(expected_id)):
                            continue
                    if clause.key in records:
                        raise ValueError(f"Duplicate clause {clause.key}")
                except (ValueError, AttributeError) as error:
                    raise ValueError(f"{path}:{number}: {error}") from error
                records[clause.key] = clause
    return list(records.values())
