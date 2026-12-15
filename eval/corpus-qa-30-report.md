# Initial English exploratory review

On 4 December 2026, Streamlit AppTest submitted each question through the search form. The run used the Extended profile, a base top-k of 5, Ollama with Qwen3 4B, and prompt version 2.2. The reference answers were prepared from the archived English provisions. A complete response met all required answer points or correctly reported the known evidence gap. A partial response omitted at least one answer point. A failure gave an incorrect applicability judgment or returned no usable answer when the case required one.

| Question type | Complete | Partial | Failed |
| --- | ---: | ---: | ---: |
| Exact provision reference | 10 | 0 | 0 |
| Natural-language lookup | 9 | 3 | 0 |
| Product applicability | 1 | 1 | 0 |
| Evidence gap | 2 | 0 | 0 |
| **Total** | **22** | **4** | **0** |

The test was a purposive sample used to diagnose problems. Of the 24 cases with reference provisions, 23 retained all required provisions. The four partial cases distinguish evidence lost between retrieval and selection from incomplete responses given the available evidence.

| Case | Assessment | Observation |
| --- | --- | --- |
| T01 | Complete |  |
| T02 | Complete |  |
| T03 | Complete |  |
| T04 | Complete |  |
| T05 | Partial | The target safety-integration provision ranked fourth and was dropped when only three provisions were retained. The response omitted the prescribed order. |
| T06 | Complete |  |
| T07 | Complete |  |
| T08 | Partial | The excerpts covered restarting after an emergency stop. They omitted the passage explaining that emergency stop supplements other safeguards, even though it was available for selection. |
| T09 | Complete |  |
| T10 | Complete |  |
| T11 | Complete |  |
| T12 | Complete |  |
| T13 | Complete |  |
| T14 | Complete |  |
| T15 | Complete |  |
| T16 | Complete |  |
| T17 | Complete |  |
| T18 | Complete |  |
| T19 | Complete |  |
| T20 | Partial | The app showed how long the documentation must be retained. It omitted the requirement to install components in accordance with their intended-use information, which was present in the available evidence. |
| T21 | Complete |  |
| T22 | Complete |  |
| T23 | Partial | The app listed the voltage bands without comparing them with the 230 V AC input and 48 V DC output. It left the question about excluding the charger on the basis of its output unresolved. |
| T24 | Complete |  |
| T25 | Complete |  |
| T26 | Complete |  |

The [question file](corpus-qa-30.jsonl) holds the English inputs and reference answers. The [archived outputs](../report/evidence/corpus-qa-30-20261204.jsonl) show the observed results for T01–T26. Both filenames retain the original run label. The [verification history](verification.md) describes the paired rerun.
