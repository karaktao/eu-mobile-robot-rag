# Designing a RAG-Based Knowledge System for EU Industrial Mobile Robot Compliance

## A Proof-of-Concept Study

**Semester Project Report**\
**17 December 2026**\
**Student** Yi Huang\
**Supervisor** Prof. Thibault Estier\
**Live demo** [https://eu-mobile-robot-rag.streamlit.app/](https://eu-mobile-robot-rag.streamlit.app/)\
**Source code** [https://github.com/karaktao/eu-mobile-robot-rag](https://github.com/karaktao/eu-mobile-robot-rag)

## Abstract

How reliably can an engineer trace an answer about warehouse mobile robots to the relevant EU provisions? This study evaluated a retrieval-augmented prototype that selects passages using rules or a local language model. The public configuration contains 75 provisions from three directives. An initial review of ten questions found eight complete and two partial responses. A later check traced all 27 excerpts to the archived texts and found the conditions previously omitted in the two partial responses. A separate local experiment used 1,575 English records from legislation and technical documents. On the same 130 development questions with target records, the number with every target in the first five results increased from 103 to 128. The revised system achieved this on 39 of 45 held-out questions with target records. On 17 of 21 held-out regulatory questions, the answer cited every target record. Two of those responses still omitted essential information. These observations support using the prototype to locate and inspect source material. Checking whether the selected passages answer the question remains essential.

## 1. Introduction

A warehouse engineer checking the retention period for a technical file needs two details from Annex VII A of the Machinery Directive. The first is a minimum period. The second is the event that starts the clock, which matters when a vehicle is manufactured in series. A search result can name the right annex and still leave the engineer unable to calculate a date. This is the problem examined in question Q04.

The project examines how a small-scale retrieval-augmented generation (RAG) knowledge system can support source-grounded question answering on selected EU regulations relevant to industrial mobile robots. It addresses three research questions.

1. **RQ1 — Requirements.** What are the key requirements for a RAG-based regulatory question-answering system?
2. **RQ2 — Design.** How can selected official EU regulatory documents be integrated into a RAG prototype to provide source-supported regulatory answers?
3. **RQ3 — Verification.** Can the prototype provide accurate answers supported by verifiable citations in selected EU regulatory scenarios?

The primary scope is selected provisions of Directive 2006/42/EC applicable to the study topics. Selected EMC and low-voltage provisions extend the corpus. Comprehensive technical standards, full CE conformity assessment, EU–US comparison, and enterprise deployment are outside the study scope. The report evaluates the prototype against archived sources and the questions in the project dataset.

The public demonstration uses ten questions to examine what a reader can verify from the displayed text. The local experiment asks a narrower question across a larger collection of regulations and technical standards. How often do the first five results contain every record needed for a given question?

## 2. Related Work

### 2.1 Retrieving regulatory passages

Lewis et al. (2020) combine a pretrained language model with an external document index. For regulatory questions, Aushev et al. (2025) use BM25 to shortlist passages before applying transformer embeddings. Shortlisting reduces the number of passages that require semantic processing, but a passage omitted at this stage cannot be recovered by reranking that shortlist.

BM25 rewards lexical matches and accounts for term frequency and document length (Robertson & Zaragoza, 2009). Dense retrieval can match a question to a passage through vector representations (Karpukhin et al., 2020). In this study, a query about boarding a truck may need a paragraph headed “Means of access”. The local search combines the two rankings using a weighted adaptation of reciprocal rank fusion (Cormack et al., 2009). This lets a passage enter through either ranking before the application applies document and heading preferences.

### 2.2 Evidence selection and verification

Gao et al. (2023) evaluate citation quality alongside answer quality, while Es et al. (2024) distinguish retrieval relevance, answer relevance, and faithfulness to the supplied context. Sun et al. (2025) study regulatory obligations and contextual facts in a more comprehensive compliance-checking framework. In this prototype, those distinctions motivate separate checks for provision coverage, traceability, answer completeness, and missing applicability facts. [Gao et al.](https://aclanthology.org/2023.emnlp-main.398/) · [Es et al.](https://aclanthology.org/2024.eacl-demo.16/) · [Sun et al.](https://aclanthology.org/2025.coling-main.178/)

A reference-location request can be satisfied by finding the correct page. A question asking how two provisions differ requires passages from both sources that express the relevant distinction. This study therefore scores retrieval, citation coverage and answer completeness separately. It uses predefined record keys and case review rather than automated RAGAs scores.

### 2.3 Implications for this design

The choice of output changes what a reviewer must inspect. In a generated summary, a reviewer must check whether the wording follows from the cited passage. In the main experiment the system displays the passage itself. The remaining risk is selection. For example, an exception can be copied accurately while the rule it qualifies is omitted. This led to a case-level check of requested conditions alongside the excerpt-level check of source identity.

## 3. Research Method and Requirements

Following Peffers et al. (2007), the project linked a problem identified in practice to an artefact and an evaluation. The proposal condensed this process into three phases. The requirements in Table 3-1 guided corpus preparation, the prototype implemented them, and the ten scenarios tested the resulting behaviour. Reviewing its outputs exposed omissions even when the expected provisions were present. This finding motivated separate checks of candidate retrieval, displayed evidence and passage selection in the later evaluation. [Corpus documentation](../corpus/README.md) · [Verification history](../eval/verification.md)

### 3.1 Requirements and original verification

*Table 3-1. Requirements and evidence from the original demonstration*

| ID | Requirement | Implementation | Verification and outcome |
|---|---|---|---|
| R1 | Retrieve relevant provisions for natural-language or explicit references | Exact act and provision matching, BM25, and configured cross-references | Required evidence retained in 9/9 applicable baseline cases. The exploratory T05 query exposed a gap between candidate retrieval and evidence selection. |
| R2 | Provide an answer grounded in the selected regulatory text | Source passage selection and bounded, rule-based checks | Eight complete responses and two partial responses across Q01–Q10. |
| R3 | Let users verify citations against the regulatory source | Act and clause identifiers, version date, source panel, and official link | 27/27 displayed baseline citations matched the archived text and source anchors. The local UI smoke test exercised citation navigation. |
| R4 | Indicate missing facts and unavailable evidence | Product information and corpus coverage checks | Q09 requested missing product facts. Q10 identified the requested regulation as outside the index. |
| R5 | Provide a minimal, demonstrable interface | Streamlit search, result panel, and source panel | Local UI smoke test passed with Python networking limited to loopback. |

### 3.2 Corpus construction and evidence boundaries

The three profiles overlap. A record is an indexed unit, which may represent one provision or a fragment of a longer text. The counts below cannot be added across profiles. The core and extended texts use archived English consolidations dated 30 May 2026. Full also indexes the 27 July 2026 snapshot of Regulation (EU) 2023/1230.

*Table 3-2. Indexed records by profile*

| Profile | Records | Coverage and use |
|---|---:|---|
| Machinery | 61 | Selected provisions of Directive 2006/42/EC for machinery lookup. |
| Extended | 75 | Adds 14 EMC and low-voltage provisions. Public ten-case demonstration. |
| Full | 1,575 | Adds 283 regulation records, 17 checked excerpts and 1,200 reference records. Local English evaluation. |

In Full, 358 legal records can support regulatory answers. The checked excerpts support bounded lookups in ISO 3691-4:2023. The remaining material includes robot integration, industrial cybersecurity and battery standards. Of the 1,200 reference records, 676 were pending review at the English build. Reference pages help readers locate the source. A page match alone cannot establish a technical requirement or a product verdict. [Corpus](../corpus/README.md) · [English inventory](../eval/english-upgrade.md)

### 3.3 Iteration and evaluation design

The original five requirements in §3.1 describe the first demonstration. The larger collection exposed three additional checks. A series name should find relevant parts without silently substituting a requested edition. A comparison should retain both sources. The interface should distinguish locating a reference from substantiating an answer. We tested these checks by holding the English collection fixed and changing the retrieval and evidence logic from commit `f908572` to `2976d92`. This comparison measures the combined revision. It cannot isolate the effect of adding documents or of any single ranking rule.

The 200 English questions were developed with AI assistance from this collection. Each positive case has expected points, source identifiers and a provision or physical PDF page. Missing-source cases identify the absent edition or work. Unrelated requests test restraint. The 150 development cases informed revisions. The 50 reserved cases were evaluated only after fixing the candidate version and scoring rules. The sets share topics and documents but no target record keys. The ten public questions remain a separate demonstration.

Validation of the question files and answer keys found 200 distinct questions. Across 175 positive cases, 195 target assignments referred to 176 distinct records. Of these assignments, 47 pointed to material awaiting review and counted only for source location. The split tests new record keys within a familiar library. It cannot establish performance on unfamiliar documents or questions written independently by engineers.

*Table 3-3. English questions by task and split*

| Task | Development | Reserved | Success criterion |
|---|---:|---:|---|
| Regulatory answer | 59 | 21 | Check cited records and coverage of expected points separately. |
| Reference location | 71 | 24 | Find all required source records in the interface. |
| Missing source | 12 | 3 | Acknowledge the gap without substituting an edition. |
| Unrelated request | 8 | 2 | Withhold unsupported claims and explain the boundary. |

## 4. Prototype Design and Implementation

### 4.1 System architecture and data flow

The public installation defaults to Extended when the local materials manifest is absent. The local build defaults to Full. To reproduce a case, select the profile explicitly. A document can be archived on disk without belonging to the selected index. For instance, Q10 tests an unavailable regulation in Extended. Reusing its expected refusal in Full would penalise the system for locating an indexed document.

![Corpus preparation and query processing](figures/architecture-en.svg)

*Figure 4-1. Baseline workflow. (A) Preparation of legal records and local PDF references. (B) The selected index constrains retrieval. An unavailable source can be detected before search, whereas missing product facts can emerge after the relevant provision has been found.*

Official records retain their identifiers, version dates, source links and archived text. PDF processing retains page references and review status after text extraction or OCR. English filtering changed the searchable local inventory from 2,375 multilingual records to 1,575 English records without deleting the archived PDFs. The local vector index can contain several windows for one record. Retrieval maps window scores back to the source record. [Corpus loader](../rag_app/corpus.py) · [Semantic index](../rag_app/semantic.py)

### 4.2 English retrieval and ranking

An explicit provision takes priority. For general questions, LlamaIndex BM25 ranks lexical matches. With a compatible local index, the hybrid path also embeds the query using all-minilm:22m. It combines reciprocal ranks with weights 1.0 for lexical and 0.8 for semantic results and a rank offset of 15. Heading overlap, structural labels and inferred document names can then change the order. If embeddings are unavailable, the application can fall back to lexical search. [Retriever](../rag_app/retrieval.py) · [Ranking rules](../rag_app/ranking.py)

Both experimental versions use this fusion rule. For a record with lexical rank b and semantic rank d, both starting at one, the score before heading and document adjustments is given by the following equation.

**S = 1 / (15 + b) + 0.8 / (15 + d)**

The semantic list includes up to 50 records with similarity of at least 0.30. A record absent from one list receives no contribution from that list. These parameters are implementation choices. The comparison in §5.4 tests the subsequent changes in query interpretation, vocabulary and ranking together.

The revision recognises selected series names, separates certain bibliographic references from requests for a second document and expands engineering vocabulary. For example, a query about boarding a truck can also match wording about access. When several sources are identified, the retriever promotes a leading candidate from each. Cross-references and subquestion matches can extend the evidence list beyond five. Evaluation at rank five uses only the first five raw results. [Reference parsing](../rag_app/references.py)

### 4.3 Evidence selection and response boundaries

**Answer construction.** The answer service divides each provision into passages that can be selected individually and retains the link from each passage to its provision. It groups list items with their introductory text where applicable so that passages retain the context needed to interpret the items. For certain question patterns, such as a direct query about how long a technical file must remain available, the prototype selects passages using predefined rules. Other questions can proceed to model-based selection. In the local configuration, Qwen3 4B runs through Ollama and receives the question and candidate passages. It returns a structured list of passage identifiers. The application checks the format and verifies that every returned identifier belongs to the supplied passages, then displays the corresponding archived text with provision citations. [Passage construction and prompts](../rag_app/prompts.py) · [Answer service](../rag_app/service.py) · [Local setup](../README.md)

**Evidence-grounded answer generation.** An optional step added after the main experiment produces a short English answer from selected excerpts. Each sentence links to its sources. If the checks fail, the excerpts remain available (Appendix D). [Generation and checks](../rag_app/grounded.py)

**Gap handling.** Before retrieval, the system checks whether explicitly requested legislation and provisions are in the selected index. If a matching record is unavailable, the interface explains the scope of the corpus or asks the user to check the reference. After retrieval, the answer service checks that the retained evidence still covers explicit references. The system reports an evidence gap when retrieval returns no candidates, the required provisions are absent from the retained evidence, or the model selects no supporting passage. [Coverage checks](../rag_app/coverage.py) · [Answer service](../rag_app/service.py)

For some questions, the relevant provisions are available and applicability still depends on product facts. For a separately marketed charger, for example, the prototype can locate the Low Voltage Directive's scope and exclusions. If details such as the rated voltage, the current type, or potential exclusions are missing, the system requests the relevant information and defers the applicability determination. [Product fact checks](../rag_app/coverage.py) · [Baseline questions](../eval/questions.jsonl)

### 4.4 User interface and source traceability

Figures 4-2 to 4-4 show local Streamlit results in Extended (75 records, 2976d92). Appendix C gives the full questions. [Web interface](../app.py) · [Local setup](../README.md)

In Q04 the highlighted source gives both the retention period and the starting point for series production.

![Q04 answer and highlighted passage](figures/ui-Q04.png)

*Figure 4-2. Q04. The citation opens Annex VII A of Directive 2006/42/EC. The source panel shows the consolidation date and highlights the passage used in the answer.*

Q09 requires charger specifications from the user. Q10 requires another source.

![Q09 request for charger specifications](figures/ui-Q09.png)

*Figure 4-3. Q09. The application retrieves five records and requests the missing product facts before deciding applicability.*

![Q10 legislation outside the selected index](figures/ui-Q10.png)

*Figure 4-4. Q10. Extended returns no indexed source for Regulation (EU) 2023/1230 and offers an external link. Full includes this regulation.*

## 5. Demonstration and evaluation

### 5.1 Procedure

The baseline used the extended corpus, Top-K 5, prompt version 2.2, and Qwen3 4B through local Ollama on Windows. The ten English cases covered specific provision lookup, comparison across provisions, conditions and exceptions, missing product facts, and unavailable legislation. The 4 December reassessment reproduced the recorded answer texts, evidence IDs within the answers, and response statuses for the ten cases. [Baseline questions](../eval/questions.jsonl) · [Archived baseline run](evidence/ollama-4b-fix-v22.jsonl)

The review applied four checks.

1. **Evidence coverage.** Check that the selected evidence contains every predefined reference provision for each applicable question.
2. **Citation traceability.** Check that each displayed citation resolves to the corresponding excerpt and anchor in the archived official source.
3. **Answer completeness.** Compare the displayed response with all reference points. Mark a case complete when all points are covered, partial when a material point is omitted but the main response is supported, and failed when the core answer or expected behaviour is incorrect.
4. **Uncertainty handling.** Check that the system identifies the relevant information gap and withholds an applicability conclusion in the missing-facts or missing-legislation cases.

### 5.2 Original ten-case review

*Table 5-1. Original ten-case evaluation*

| Measure | Result |
|---|---:|
| Expected response status | 10/10 |
| Complete required evidence in the selected set | 9/9 applicable cases |
| Displayed citations traceable to the archived source | 27/27 |
| Manual review against the reference answers | 8 complete, 2 partial |
| Expected handling of insufficient information | 2/2 cases |

*Table 5-2. Case-level findings for the original prototype*

| Case | Expected focus | Observed result and verdict |
|---|---|---|
| Q01 | Responsible party and pre-market duties | Article 5(1) identified the manufacturer or authorised representative and covered the six duties. **Complete** |
| Q02 | Intended use and foreseeable misuse | The General Principles excerpt covered machinery limits, risk assessment and reduction, and the link to design. **Complete** |
| Q03 | Unplugging and stored energy | The response covered the verification condition, safe energy dissipation, and measures for circuits that remain connected. **Complete** |
| Q04 | Technical file retention | Annex VII A gave the minimum period and the starting point for series production. **Complete** |
| Q05 | Travelling function and emergency stopping | The excerpts covered the travelling-function exception and emergency-stop applicability exceptions. They omitted the role of emergency stop as a backup to other safeguards and the rule that disengaging it only permits restarting. **Partial** |
| Q06 | Machinery electrical hazards and separate low-voltage scope | The response distinguished the conformity-assessment rules and quoted the voltage range and exclusions reference. It omitted the provision's explicit electrical hazard prevention requirement. **Partial** |
| Q07 | EMC emissions and immunity | Article 6 and Annex I point 1 covered both the emissions limit and immunity in intended use. **Complete** |
| Q08 | Voltage ranges and location of exclusions | Article 1 gave both voltage ranges and directed the user to Annex II, which was also cited. **Complete** |
| Q09 | Charger with unknown ratings and exclusions | The system requested the rated voltage, current type, and Annex II exclusion information. **Complete** |
| Q10 | Regulation outside the retrieval corpus | The system identified Regulation (EU) 2023/1230 as outside the selected corpus. **Complete** |

### 5.3 Recheck of the public prototype

On 15 December 2026 the same ten questions were submitted to the Extended answer service at `2976d92`, with prompt 2.4, Top K 5 and local Qwen3 4B. All ten response states matched the expected states, and all nine cases with target provisions retained them. Eight answers returned excerpts. Q09 requested product facts and Q10 identified an unavailable instrument. These two cases test restraint and are excluded from the count of substantive answers.

All 27 excerpt links resolved to evidence records. After whitespace normalisation each excerpt matched the cited record and the archived XHTML within 2,500 characters of the corresponding anchor. The unit is an excerpt, so a provision quoted several times contributes several matches. This check does not establish completeness. [Current run](evidence/core-2976d92.jsonl) · [Archived texts](../corpus/sources/)

A separate AI-assisted comparison with the frozen reference points found the requested points in all eight excerpt responses. Q05 now includes the supplementary role of emergency stopping and the distinction between resetting and restarting. Q06 now includes electrical hazard prevention alongside the assessment rules and the separate voltage scope. Q08 locates Annex II and shows examples, not its entire contents. This was a check against known development questions. No new human or independent expert grade is claimed.

### 5.4 Matched retrieval experiment on Full

Each version processed the same 150 English queries. The 130 positive cases required 145 records, including 15 cases with two sources. A first hit means that the top record belongs to the target set. Any hit at five requires at least one target. Complete coverage at five requires every target key. Record recall counts keys across questions. The 20 negative cases have no target records. An alternative passage may be useful but receives no exact-key credit.

*Table 5-3. Paired retrieval results on the development questions*

| Measure | Baseline f908572 | Revised 2976d92 |
|---|---:|---:|
| First hit | 63/130 (48.5%) | 90/130 (69.2%) |
| Any hit at five | 109/130 (83.8%) | 130/130 (100%) |
| Complete at five | 103/130 (79.2%) | 128/130 (98.5%) |
| Record recall at five | 116/145 (80.0%) | 143/145 (98.6%) |
| Cross-document, complete | 7/15 | 13/15 |
| Conversational wording, complete | 7/15 | 15/15 |

The revised system retained all 103 previously complete cases and added 25. At rank one, 32 improved and five regressed (D070, D096, D105, D141 and D148). D068 still missed the specified regulation article. D075 located the truck handbook but missed the specified battery page. These are paired development results. The development process used these queries when revising vocabulary and ranking.

The 25 gains were distributed across both tasks. Complete retrieval rose from 46 to 58 of 59 regulatory questions and from 57 to 70 of 71 reference requests. Four of the five lost first hits were regulatory questions. A reader who opens only the first result may therefore miss a provision that remains visible in the list.

![Complete top-five retrieval by development category](figures/coverage-en.svg)

*Figure 5-1. Each bar shows the proportion of questions for which the first five results contained every target record. The fractions give the question counts. The two versions used identical questions within each category.*

Conversational and cross-document cases accounted for 14 of the 25 additional complete retrievals. The baseline already covered all battery and cybersecurity cases on this measure, leaving no room to observe a gain in either group.

### 5.5 Interface and citation checks

Streamlit AppTest exercised all 150 baseline cases. Of 59 regulatory questions, 46 displayed all required records and 40 cited all of them. In D099 the selected article was correct but the answer contained only its number and heading. The external regulation requested by the user was missing. On eight unrelated requests the system withheld substantive answers, yet six responses directed users to irrelevant pages.

The revised development UI run covered 83 cases. Reference location improved from 55/71 to 70/71. D024 and D046 previously failed because a cited work was mistaken for a second request. D008, D060 and D102 previously failed on series names. All five now display the targeted records. Both versions explicitly identified missing sources in 12/12 cases. The revised development run omitted the 59 regulatory and eight unrelated requests, so no paired conclusion about overall answer accuracy or latency follows.

### 5.6 Reserved questions

For the 50 reserved questions, the frozen revision retrieved a target first in 27/45 positive cases (60.0%). All required records appeared in the first five for 39/45 (86.7%). The remaining six had no exact hit. The system found 42/50 required records. It covered 3/5 cross-document cases and 2/5 conversational cases. With only five cases in each subgroup, one question changes its percentage by 20 points.

All 50 questions were also submitted through Streamlit AppTest using the same profile. The separate checks below follow the intent of each task.

*Table 5-4. Interface results for the 50 reserved questions*

| Task | Observed result | Interpretation |
|---|---|---|
| Regulatory answer | 18/21 displayed all target records, 17/21 cited all | Four cases lacked a required citation. H002 had the target in the displayed evidence but used a different passage. |
| Reference location | 21/24 displayed all target records | All 24 returned a caution about insufficient evidence. Readers still had access to source locations. |
| Missing source | 3/3 identified the gap | The system did not silently substitute an available edition. |
| Unrelated request | 1/2 withheld an answer | H035 reported insufficient evidence. H028 returned machinery excerpts for a football question. |

Two cases illustrate the limits of citation counts. H009 requested the directive numbers referenced in two electricity-supply provisions. Both records were cited, but the excerpts omitted the numbers. H046 asked for default servicing conditions. Both excerpts began with exceptions and omitted the defaults. Consequently 17/21 measures citation coverage only. A full independent assessment of answer correctness remains open.

## 6. Discussion and Limitations

**RQ1. Requirements.** The contrast between Q09 and Q10 gives a practical requirement for uncertainty handling. The system should tell the reader what would resolve the gap. A charger rating can be supplied by the user. An absent regulation calls for another source. A reference page awaiting review needs verification against the original.

**RQ2. Design.** D024 illustrates why the retriever and the answer service were evaluated separately. Both versions placed the target first. The earlier service treated a standard mentioned in the question as a second document request and withheld the page. After the reference parser changed, the page became visible even though its rank had not changed. The improvement here came from interpreting the request.

**RQ3. Verification.** The ten selected cases demonstrate traceable answers and two forms of restraint. Across the broader collection, exact coverage fell from 98.5% on development questions to 86.7% on reserved questions. The sets differ in composition. The contrast warns against extrapolating the development result to new users. The reserved set was evaluated only on the revised version and cannot establish a gain over the baseline on unseen questions.

The errors suggest two distinct checks for a future revision. H002 requires better selection among records already visible to the user. For H009 and H046, checking that the answer includes both sources would still miss the error. A reviewer must also check for the specific information requested, such as a designation or a default condition. H028 shows that even a genuine source can be irrelevant to the request.

**Limits.** The questions were written from the collection. Their wording may be closer to the sources than an engineer’s spontaneous request. OCR quality, version coverage, alternative relevant passages and judgement about completeness introduce uncertainty. The local library requires access to the underlying material. In the CPU baseline, the median UI time was 73.89 seconds on 59 requests that invoked the model and 1.16 seconds on the other 91. Those groups differed in difficulty and the run included cold starts. A separate timing study would be needed to estimate model overhead.

## 7. Conclusion

For warehouse automated guided vehicles (AGVs) and autonomous mobile robots (AMRs), the prototype retrieved all target records in 39 of 45 reserved searches with specified sources. The public demonstration also let readers trace each of 27 excerpts to its archived provision. The most useful distinction for further development is between finding a provision and selecting the sentence that answers the question. In H046, both citations led to the expected provisions, yet the selected passages gave only the exceptions. A follow-up study should ask engineers to submit their own questions and have reviewers check each requested condition against the excerpts and their surrounding text.

**Use of AI.** AI tools assisted with question construction, comparison of recorded responses against reference points, editing, translation and document preparation. The historical manual assessment and subsequent AI-assisted checks are reported separately in §§5.2–5.3.

## References

- Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). [A Design Science Research Methodology for Information Systems Research](https://www.jmis-web.org/articles/765). *Journal of Management Information Systems*, 24(3), 45–77.
- Lewis, P., et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. Advances in Neural Information Processing Systems, 33, 9459–9474. [Proceedings](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html)
- Gao, T., Yen, H., Yu, J., & Chen, D. (2023). *Enabling Large Language Models to Generate Text with Citations*. EMNLP, 6465–6488. [ACL Anthology](https://aclanthology.org/2023.emnlp-main.398/)
- Es, S., James, J., Espinosa Anke, L., & Schockaert, S. (2024). *RAGAs: Automated Evaluation of Retrieval Augmented Generation*. EACL System Demonstrations, 150–158. [ACL Anthology](https://aclanthology.org/2024.eacl-demo.16/)
- Aushev, I., et al. (2025). *RAGulator: Effective RAG for Regulatory Question Answering*. RegNLP, 114–120. [ACL Anthology](https://aclanthology.org/2025.regnlp-1.18/)
- Sun, J., Luo, Z., & Li, Y. (2025). *A Compliance Checking Framework Based on Retrieval Augmented Generation*. COLING, 2603–2615. [ACL Anthology](https://aclanthology.org/2025.coling-main.178/)
- Robertson, S., & Zaragoza, H. (2009). [The Probabilistic Relevance Framework: BM25 and Beyond](https://doi.org/10.1561/1500000019). *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Karpukhin, V., et al. (2020). [Dense Passage Retrieval for Open-Domain Question Answering](https://aclanthology.org/2020.emnlp-main.550/). *EMNLP*, 6769–6781.
- Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). [Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods](https://doi.org/10.1145/1571941.1572114). *SIGIR*, 758–759.
- European Parliament and Council. Directive [2006/42/EC](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1), Directive [2014/30/EU](https://publications.europa.eu/resource/cellar/671d8a5c-5389-11f1-b3e2-01aa75ed71a1.0006.02/DOC_1), Directive [2014/35/EU](https://publications.europa.eu/resource/cellar/28a368e1-2d74-11f1-906d-01aa75ed71a1.0007.02/DOC_1) and Regulation (EU) [2023/1230](https://publications.europa.eu/resource/cellar/4dffb5bc-9090-11f1-9262-01aa75ed71a1.0007.02/DOC_1). [Archived official XHTML and version information](../corpus/README.md)

## Appendix A. Reproduction

The [online demonstration](https://eu-mobile-robot-rag.streamlit.app/) searches the 75 Extended provisions. Its [hosted implementation](https://github.com/karaktao/eu-mobile-robot-rag/tree/40db21e215c5e40577ec84715e9cacf00f073663) supports optional OpenCode Go selection and synthesis. Leave synthesis off to reproduce Chapter 5.

Run the following commands at the project root after installing the locked dependencies and downloading Qwen3 4B to Ollama. Use a new output filename for each evaluation run.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eval.smoke_ui
.\.venv\Scripts\python.exe -m eval.run --profile extended --backend ollama --model qwen3:4b --output runs/report-baseline.jsonl
```

Set the profile explicitly when reproducing results. The public files suffice for the ten Extended questions. Those runs use the answer service, while the smoke test exercises the interface. Full requires separately available materials, OCR records and the local vector index. [Setup](../README.md) · [Per-question evidence summary](evidence/english-evaluation-2976d92.csv)

## Appendix B. Earlier exploratory studies

These earlier studies used different questions and scoring rules. Their results are excluded from §5.

### B.1 Thirty exploratory cases

The additional suite submitted 30 cases through the Streamlit test harness. It included 10 exact-reference, 12 natural-language, two scope, two evidence-gap, and four Chinese queries. All 30 cases returned results without a recorded UI error. Among the 28 cases with predefined provision identifiers, 26 had all required provisions in the ranked candidates, 24 retained them in the evidence supplied to the answer stage, and 23 cited them in the displayed response. The separate manual review graded 23 cases complete, five partial, and two failed. The complete cases include two appropriate notices for out-of-corpus requests. [Exploratory dataset, English subset](../eval/corpus-qa-30.jsonl) · [Archived English subset, 26 cases](evidence/corpus-qa-30-20261204.jsonl) · [Manual review](../eval/corpus-qa-30-report.md)

T05 asked for the order of inherent safety, safeguarding and residual-risk communication. The response showed related warning provisions, but Annex I 1.1.2, ranked fourth, was dropped when only the top three provisions were retained. In T20, the evidence included the expected provisions, but the displayed response cited only the provision covering documentation retention and did not give the requested installation-practice explanation. The four Chinese probes retained the required evidence in one case. The successful query included an explicit act and provision reference. These historical probes are excluded from the English benchmark.

### B.2 Earlier multilingual library, 13 December 2026

The earlier Full index comprised 75 directive records, 283 regulation records, 17 checked excerpts and 2,000 references, of which 1,231 awaited review.

The same 100 questions were run against all three profiles. A pass required the target clause or page among the first five results for 45 questions, the requested source for 40, both sources for 10, or no retrieval and an insufficient-evidence response for five unavailable editions or documents.

*Table B-1. Historical results for the multilingual library*

| Profile | Records | Clause /45 | Source /40 | Pair /10 | Absent /5 | Total /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Machinery | 61 | 10 | 0 | 0 | 5 | 15 |
| Extended | 75 | 16 | 0 | 1 | 5 | 22 |
| Full | 2,375 | 45 | 40 | 10 | 5 | 100 |

The full profile initially passed 99 cases. A definitions query ranked incidental mentions ahead of the relevant article. Giving matching headings priority raised the total to 100 on the same questions. The questions include explicit document identifiers and were reused during tuning. These scores measure retrieval and coverage on this set. They do not measure answer accuracy or generalisation to unseen queries.

Eleven groups of ISO 3691-4:2023 excerpts were checked against PDF pages. Table navigation points to the original page. Cell values, figures and product conformity still require independent review. The local library remains outside the public repository.

## Appendix C. Evidence for the reported results

### C.1 Questions shown in the interface

- **Q04** Under Directive 2006/42/EC Annex VII A, for how long must the technical file be available to competent authorities after manufacture?
- **Q09** Does Directive 2014/35/EU cover a separately marketed charger if its rated AC and DC voltages and any Annex II exclusion are unknown?
- **Q10** What do Articles 51, 52 and 54 of Regulation (EU) 2023/1230 say about a warehouse AMR placed on the market after 20 January 2027?

The files [ollama-4b-fix-v22.jsonl](evidence/ollama-4b-fix-v22.jsonl) and [core-2976d92.jsonl](evidence/core-2976d92.jsonl) use the same question IDs. Compare Q05 and Q06 across the two files to inspect the omitted and recovered conditions. The [reference points](../eval/questions.jsonl) specify what the review checked.

### C.2 Full-profile results by run

*Table C-1. Retrieval and interface sample sizes by run*

| Run | Questions | UI tested | First hit | Any at five | All at five |
|---|---:|---:|---:|---:|---:|
| D · f908572 | 150 | 150 | 63/130 | 109/130 | 103/130 |
| D · 2976d92 | 150 | 83 | 90/130 | 130/130 | 128/130 |
| H · 2976d92 | 50 | 50 | 27/45 | 39/45 | 39/45 |

The 350 rows comprise two runs of the same 150 development questions and one run of 50 reserved questions. Only positive cases contribute to the last three columns of Table C-1.

The file [english-evaluation-2976d92.csv](evidence/english-evaluation-2976d92.csv) contains one row per run and question. D identifies development cases and H identifies reserved cases. Match on both version and ID. The columns first, any5 and all5 encode rank-one, any and complete top-five hits. The hits column counts target records found. The columns display and cited indicate whether all target records appeared in interface evidence or in answer citations. Blank fields indicate untested or inapplicable measures. The table omits licensed passages.

### C.3 Selected cases for audit

*Table C-2. Selected cases for checking the evaluation*

| Case | Observation | What to check |
|---|---|---|
| D024 | Both versions ranked the target first. Only the revision displayed it. | Compare first and display across versions. |
| D075 | Of the two targets, only the truck handbook appeared in the first five. | Check hits against the two targets, including the battery page. |
| H002 | The interface displayed the target but the answer did not cite it. | Compare display with cited. |
| H009, H046 | Both cases cited the two target records but omitted requested details. | Read §5.6 alongside the citation flags. The flags alone cannot establish completeness. |
| H028 | The system answered an unrelated request. | Compare the task and status fields. |

The [evidence index](evidence/README.md) records the scope of each file. The Full summary omits licensed text and cannot independently establish whether a passage supports an answer.

## Appendix D. Evidence-grounded answers

**Scope.** The 17 December extension adds a short answer above the selected text. Figures 4-1 to 4-4 document the earlier workflow. The same index, ranking and passage selection feed both views. The reader can follow the citation from a sentence to the source and compare the wording with the excerpt.

**Generation and review.** Only selected evidence from an answered question enters the generator. A missing product fact or a reference-only source blocks synthesis. The model returns sentences with passage numbers. The application rejects unknown numbers, checks numerical tokens against the cited text and requires coverage of the selected sources. A second call to the same model checks support and completeness. Both passes can make the same mistake. A valid link alone cannot establish that a statement follows from its source.

**Online demonstration.** With generation enabled, Q04 returned a sentence citing S1. It retained the minimum period of ten years and distinguished manufacture of a single machine from production of the last unit in a series. For Q07 the application withheld the summary and displayed the excerpts. These two observations illustrate the interface behaviour. They do not estimate the accuracy of the hosted model.

**Failure handling.** The hosted application uses Jev for optional passage selection and DeepSeek V4.1 Flash for writing and review. If the service fails, the reader can still inspect the original sources. A rule can restate the technical-file period when the entire selected sentence matches the known wording, including the condition for series production. The interface labels this fallback separately.

**Retrieval replay.** A repeat of the 200 English searches on Full reproduced complete top-five coverage for 128 of 130 development cases and 39 of 45 reserved cases with targets. One query (D096) required a repeat after the embedding service fell back to lexical search. Only hybrid results enter these counts. The questions had already been used in Chapter 5. [Replay](evidence/retrieval-replay-20261217.jsonl)

**Generation checks.** The local replay used Qwen3 4B with the archived excerpts held fixed. Fifty further English prompts reuse these evidence sets. Controlled responses test the application independently of model behaviour. Ten valid inputs passed. The other forty exercised invalid passage numbers, a negative completeness decision, missing evidence or facts, and invented quantities. All forty were withheld. [Questions](../eval/generation50.jsonl) · [Control results](evidence/generation-guards-20261217.jsonl)

**Local results.** Qwen3 4B produced a displayed summary for Q04 alone among the original ten cases. Seven drafts failed the checks and two cases lacked the facts or evidence needed for synthesis. On the 50 additional prompts, only G01 produced a displayed answer. The other 29 substantive prompts yielded no summary. All ten gap cases and ten requests to invent quantities also yielded none. The low rate of displayed answers limits practical use. In Q01, for example, the draft garbled the directive number. These observations measure availability on reused evidence, not independent answer accuracy. [Ten cases](evidence/generation-ten-20261217.jsonl) · [Fifty cases](evidence/generation-fifty-20261217.jsonl)
