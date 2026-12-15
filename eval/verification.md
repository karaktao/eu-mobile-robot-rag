# Historical verification results

| Run | Evidence | What it establishes |
| --- | --- | --- |
| Original baseline | [Ten English outputs](../report/evidence/ollama-4b-fix-v22.jsonl) | Eight complete responses and two partial responses, assessed against the [baseline references](questions.jsonl). |
| Initial exploratory run | [Case assessments](corpus-qa-30-report.md) · [26 English outputs](../report/evidence/corpus-qa-30-20261204.jsonl) | 22 complete and four partial responses in the initial check. All required provisions were retained in 23 of 24 cases with reference provisions. |
| Paired regression | [26 English outputs](../report/evidence/corpus-qa-fix-v24-english-20261204.jsonl) | All 26 responses were complete. All 24 cases with reference provisions retained them after the application and prompt revisions. Because these cases helped guide development, this run establishes regression behaviour on the same inputs. |
| Wording variation | [Six English outputs](../report/evidence/corpus-qa-fix-v24-holdout-20261204.jsonl) | Six rephrasings exercised related scenarios and checked whether relevant provisions or information gaps were displayed. |
| Final development retest | [Retest summary](../report/prototype-test-report-2026-12-05.md) · [Archive index](../report/evidence/) | Tests the revised front end on the original baseline and documents unresolved English scope and compound-question failures. |

The [semester report](../report/semester-project-report-en.md) defines the assessment criteria and discusses what can be inferred from these checks. To run the available evaluators, follow the [reproduction instructions](../README.md#verify-and-reproduce).
