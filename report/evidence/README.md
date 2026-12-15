# Evaluation evidence

This archive accompanies Chapters 1–6 of the semester report. It preserves the English evaluation records needed to inspect results after moving the repository. The original run directory is ignored by Git. The historical files listed below map to the original `runs/<filename>` with the same basename. The mixed sources have been restricted to the English question scope described below.

## December 15 evaluation

[Extended recheck](core-2976d92.jsonl) contains the ten answer-service runs for commit 2976d92, prompt 2.4. The archived source links allow passage inspection. [English evaluation](english-evaluation-2976d92.csv) contains 350 rows across two runs of 150 development questions and one run of 50 reserved questions. Match version and ID together. UI fields are empty for 67 untested development cases in the revised version. The Full library and original run logs stay local. The [plot generator](https://github.com/karaktao/rag/blob/436a5dbc82d5977a92c683d9e15a8bd5f2c46920/report/figures/coverage.py) in the development repository reproduces Figure 5-1 from the CSV.

## Historical records

| Archived file | Scope and provenance |
|---|---|
| [Original baseline](ollama-4b-fix-v22.jsonl) | Ten baseline questions in their original order. Byte-for-byte copy. Uses prompt 2.2. |
| [Exploratory run](corpus-qa-30-20261204.jsonl) | The 26 English records T01–T26, kept in source order without rewriting retained lines. The four `zh` records were omitted. The `30` in the filename identifies the original run. |
| [English regression](corpus-qa-fix-v24-english-20261204.jsonl) | The 26 paired English questions, rerun on 4 December 2026 using prompt 2.4. Byte-for-byte copy. |
| [Wording variation checks](corpus-qa-fix-v24-holdout-20261204.jsonl) | Six English rephrasings H01–H06. Byte-for-byte copy. The source filename uses `holdout`. The run checks wording variation on related regulatory scenarios, and the raw records do not document an independent holdout protocol. |
| [Prior front-end retest](prototype-ui-recheck-20261204-213003.jsonl) | Ten original English questions. Byte-for-byte copy. This is the comparison run named in the 5 December retest report. |
| [5 December front-end retest](prototype-ui-recheck-20261205-064851.jsonl) | Ten English sample-button results, including observed statuses, excerpts, evidence and links. Byte-for-byte copy. |
| [5 December baseline retrieval retest](benchmark-retrieval-recheck-20261205-064916.jsonl) | Ten original English inputs, with reference provisions for nine. Retrieval-only run. Byte-for-byte copy. |
| [5 December scope boundary tests](prototype-scope-retest-20261205-064906.jsonl) | Eight English checks on dates, voltage, product applicability, and compound questions. Byte-for-byte copy. |
| [5 December targeted interface retest](prototype-deterministic-ui-retest-20261205-065005.jsonl) | Five English records, T24, `compound`, `scope_only`, Q06, and Q10. The retained records are in source order with LF line endings. The Chinese T30 record was omitted. |
| [5 December deterministic verification](prototype-deterministic-recheck-20261205-064916.json) | English and structural groups from the original JSON record. The archive retains the run metadata, file hashes, 75 literal lookups, ten baseline retrieval checks, 15 targeted English checks, and six paired English checks. The `archived_chinese` and `newer_chinese` keys were omitted and the remaining object was serialised again as JSON. |

## Retest snapshot

The [5 December retest report](../prototype-test-report-2026-12-05.md) records Git base `6554da6` with working-tree changes and a combined SHA-256 for 25 prototype, question-set, test, and corpus files:

```text
5459efb4ae8cbf3341eaf11bd4a3a8a358065e76e4e96cc15f4940fbfeafc6dc
```

This is the fingerprint recorded for the tested snapshot. The deterministic verification extract also preserves the individual file hashes recorded for that run. Prompt labels describe prompt revisions and do not uniquely identify the application snapshot. The archive comprises run outputs and verification evidence. The [baseline reference answers](../../eval/questions.jsonl), [exploratory review](../../eval/corpus-qa-30-report.md), and [corpus documentation](../../corpus/README.md) provide the comparison criteria and source context.
