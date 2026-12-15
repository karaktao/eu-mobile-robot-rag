# 5 December 2026 prototype retest

The retest used the Extended corpus, the local Ollama backend with Qwen3 4B, and the development snapshot recorded in the [evidence index](evidence/README.md). The ten original English baseline questions were submitted through the Streamlit sample-question controls and assessed against the [reference answers](../eval/questions.jsonl).

| Check | Result | Record |
| --- | ---: | --- |
| Baseline responses meeting the reference requirements | 10 of 10 | [Front-end records](evidence/prototype-ui-recheck-20261205-064851.jsonl) |
| Displayed source excerpts found in the cited archived text | 27 of 27 | [Front-end records](evidence/prototype-ui-recheck-20261205-064851.jsonl) |
| Baseline cases with required provisions retained | 9 of 9 applicable cases | [Retrieval rerun](evidence/benchmark-retrieval-recheck-20261205-064916.jsonl) |
| Exact provision lookups ranked first and source anchors found | 75 of 75 for each check | [Deterministic checks](evidence/prototype-deterministic-recheck-20261205-064916.json) |
| Additional English retrieval checks with all required provisions retained | 15 of 15 | [Deterministic checks](evidence/prototype-deterministic-recheck-20261205-064916.json) |
| Automated software tests on the development snapshot | 62 of 62 | [Snapshot provenance](evidence/README.md) |

The baseline passed its case-level assessment, including the expected evidence-gap response to Q10. The excerpt count measures how often displayed quotations matched the archived text. The answer assessment additionally checked coverage of the reference points.

## Unresolved behaviour

| Case | Observation |
| --- | --- |
| D01 and D02 | The transition prompt did not appear for an ambiguous numeric date or for an otherwise explicit dated question using the wording “mobile machine.” The control D16 triggered the prompt. |
| D03 | The compact rating range “24–60 VAC” was read as a single 60 V AC value. The spaced control D17 asked for clarification. |
| D04 | The rule assigned an exclusion to the charger using the stated purpose of a different device. |
| Compound question and D05 | The response stopped after the voltage comparison. For the targeted interface test, the service status was answered and the section heading was **Search results**, although the second request had no displayed answer. |
| D06 | The rule asked the user to check exclusions without identifying the entry relevant to the stated equipment category. |

The [scope tests](evidence/prototype-scope-retest-20261205-064906.jsonl) and [targeted interface checks](evidence/prototype-deterministic-ui-retest-20261205-065005.jsonl) preserve the inputs and observations. These failures limit the conclusions that can be drawn from the successful baseline.
