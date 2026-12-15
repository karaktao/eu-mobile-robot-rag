# Regulatory corpus

| Profile | Prepared indexes | Provisions |
| --- | --- | ---: |
| Machinery | [Machinery Directive](machinery-directive.jsonl) | 61 |
| Extended | [Machinery Directive](machinery-directive.jsonl) and [electrical safety and EMC](electrical-emc.jsonl) | 75 |

The machinery index covers selected provisions of Directive 2006/42/EC relevant to warehouse AGVs and AMRs. The extended index adds seven provisions each from Directive 2014/30/EU on electromagnetic compatibility and Directive 2014/35/EU on low voltage. The three indexed snapshots use the 30 May 2026 English consolidations. The combination of the version-specific CELEX identifier and the provision identifier uniquely identifies an index record. The official source URL points to the underlying provision.

The [Machinery Directive guide](machinery-directive.md) and [supplemental source notes](supplemental-eur-lex.md) show how these provisions were selected. The [English XHTML snapshots](sources/) are the inputs used to build the indexes. The [research notes](research-references.md) link the design and evaluation choices to published work. The separate July 2026 snapshot of Regulation (EU) 2023/1230 supports manual transition checks and sits outside both indexes.

From the project root, run the following commands to rebuild the prepared indexes. The scripts validate the input snapshots against their pinned SHA-256 digests.

```powershell
python -B corpus/build_machinery_corpus.py
python -B corpus/build_electrical_emc_corpus.py
```

## Optional local library

The public checkout needs no additional files to run Machinery or Extended. Full was evaluated with a separate collection. It adds 283 legal records, 17 checked excerpts and 1,200 English page references. The 1,575-record count applies to that build. An independently supplied collection may give different results.

The import utility expects the original archive layout. On Windows, install the locked application dependencies, enable the English and Simplified Chinese OCR language components for archival processing and install the optional adapter from the project root.

~~~powershell
.\.venv\Scripts\python.exe -m pip install --target corpus/.local/winocr winocr==0.0.15
~~~

Use the import instructions in the [project README](../README.md#corpus-and-configuration). To specify the source ZIP, pass the path with the importer's --archive option. Keep source material, OCR and the generated index private. The application filters retrieval to English. A match on a reference page does not verify its contents.
