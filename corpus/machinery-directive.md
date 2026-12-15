# Machinery Directive corpus for warehouse AGV and AMR questions

## Source and version

| Purpose | Official source |
|---|---|
| Pinned English consolidation used for retrieval | [EUR-Lex consolidated text of 30 May 2026](https://eur-lex.europa.eu/eli/dir/2006/42/2026-05-30/eng), CELEX `02006L0042-20260530`, version `006.001` |
| English XHTML used for extraction and direct clause links | [Publications Office CELLAR XHTML](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1), archived as [the unmodified snapshot](sources/02006L0042-20260530.en.xhtml) |
| Directive as originally published | [Official Journal L 157, 9 June 2006, pp. 24–86](https://eur-lex.europa.eu/eli/dir/2006/42/oj/eng), CELEX `32006L0042` |

The EUR-Lex consolidation brings together the original act and subsequent changes for documentation. The authentic texts are the acts published in the Official Journal. This selection supports the semester project's proof of concept for English-language regulatory retrieval and is not legal advice.

## Ingestion

Use [machinery-directive.jsonl](machinery-directive.jsonl) as the core retrieval input. It contains 61 records. Each record includes `clause_id`, `title`, `context`, `text`, `celex`, `language`, `version_date`, a clause-level `source_url`, a document-level `eur_lex_url`, and the local snapshot path. Where a clause refers to a footnote, the matching text and official fragment are stored separately. Index the title and context with the original text, and keep the source metadata alongside any smaller retrieval chunks.

From the project directory, regenerate the JSONL with Python 3 and the standard library.

```powershell
python corpus/build_machinery_corpus.py
```

The snapshot can be fetched through the [Publications Office CELLAR API](https://op.europa.eu/en/web/cellar/cellar-data/publications).

```powershell
curl.exe -fL -H "Accept: application/xhtml+xml" -H "Accept-Language: eng" "https://publications.europa.eu/resource/celex/02006L0042-20260530" -o corpus/sources/02006L0042-20260530.en.xhtml
```

The builder checks the archived XHTML SHA-256 `c1413966b668b5a0d5fc96b4bea8125c4b04968bba7ee5257eb521a42d8a4960` and the selected clause set. For all 61 rows, the text matched the corresponding source spans after excluding formatting, images and amendment markers and normalizing whitespace. Every cited fragment occurred exactly once in the snapshot. Annex IV retains all 23 top-level categories and their nested entries. For Annex III, the CE mark drawing is available in the linked XHTML.

Source credit © European Union, EUR-Lex. The local JSONL selects clauses and converts the XHTML layout to plain text, with editorial amendment links and images removed. Clause wording is preserved. The [EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html?locale=en) licenses consolidated texts under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Provisions by retrieval use

### Scope and market obligations

Scope, defined terms, more-specific directives, pre-market obligations, the limited presumption of conformity, procedure selection, partly completed machinery, and CE marking.

- [Article 1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-7df3ce2c-ed34-4717-9cfa-df1ea276b3af) · Scope
- [Article 2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-321e37f9-e5b4-41bf-a43b-ead0c14db75d) · Definitions
- [Article 3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-92c6cfb6-5879-4d4e-8269-4162ba9b5d66) · Specific Directives
- [Article 5](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-aae34fe0-6d9d-4e31-9ad6-a8486be28c59) · Placing on the market and putting into service
- [Article 7](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-e7e32fc6-aaac-4319-80f9-efda0d0b465b) · Presumption of conformity and harmonised standards
- [Article 12](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-abbaa5c4-1226-4947-b254-9e33e0cc0a6c) · Procedures for assessing the conformity of machinery
- [Article 13](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-b5a7cb7f-cbbd-4dac-a171-e1f39ff73009) · Procedure for partly completed machinery
- [Article 16](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-a5f028e2-c5ab-4ec6-8958-abf58de1ce3d) · CE marking

### Risk assessment and safe design

Hazard applicability, terminology, safety-integration priorities, intended use and reasonably foreseeable misuse.

- [Annex I General Principles](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-94d28b15-147e-4955-bc80-aa73c8cf82f0) · Applicability and risk assessment
- [Annex I 1.1.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-6562ccd1-34d9-475b-b5a7-c52dc6eb6a6f) · Definitions
- [Annex I 1.1.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-52e2b10f-46eb-4175-a263-3fea2df93c32) · Principles of safety integration

### Machine control, stopping and power loss

Control-system faults, control devices and starting, types of stop, control modes, and interruptions to power.

- [Annex I 1.2.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-fd846f0c-7acb-482b-a8b1-26a591bfbba3) · Safety and reliability of control systems
- [Annex I 1.2.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-7feea4ff-a930-4a61-89f0-7bf4958f14fd) · Control devices
- [Annex I 1.2.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-9c8190c2-dd1c-4ad1-aff8-b61661b48c60) · Starting
- [Annex I 1.2.4.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-057babcb-f1e4-43c7-8b05-9fbe68dc9bf3) · Normal stop
- [Annex I 1.2.4.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-b62e5ff7-9e31-4052-a44f-36577089762f) · Operational stop
- [Annex I 1.2.4.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-da397122-a122-49ac-a53f-2271381f3785) · Emergency stop
- [Annex I 1.2.4.4](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-d7bc3878-53ad-4dbb-9f2f-22e0ca30d56e) · Assembly of machinery
- [Annex I 1.2.5](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-8f6b4f5a-b354-4931-ba53-0e234915df6a) · Selection of control or operating modes
- [Annex I 1.2.6](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-cee0f325-8fc3-4a81-acda-d386b0affa29) · Failure of the power supply

### Mechanical hazards, guarding and servicing

Stability, moving parts, drift, guards and protective devices, electricity, maintenance and isolation of energy sources.

- [Annex I 1.3.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-418614b5-84ca-4986-9590-9a2bfab230c7) · Risk of loss of stability
- [Annex I 1.3.7](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-a6267ec2-f480-4a21-968b-94d23081a133) · Risks related to moving parts
- [Annex I 1.3.8](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-b9181fd7-70cd-4930-a8c0-451429350209) · Choice of protection against risks arising from moving parts
- [Annex I 1.3.8.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-a2aa5b80-8a27-4360-a863-666a66726c25) · Moving transmission parts
- [Annex I 1.3.8.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-6b2813f9-71b8-4b00-ad49-43cc4ac0d22f) · Moving parts involved in the process
- [Annex I 1.3.9](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-2a675799-9f87-4861-88aa-88356a57a240) · Risks of uncontrolled movements
- [Annex I 1.4.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-25855ced-62b9-4cf8-a851-35ad01a782e0) · General requirements
- [Annex I 1.4.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-fc88c73c-a74b-4f7c-af20-e74e03e92b22) · Special requirements for protective devices
- [Annex I 1.5.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-d5765ba5-b8c1-4d70-bab5-603c39a0835b) · Electricity supply
- [Annex I 1.6.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-e010456a-8932-4d54-81b0-041d4f9093d3) · Machinery maintenance
- [Annex I 1.6.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-86b64b7f-0daa-49ff-b14e-9ae5c419447a) · Isolation of energy sources

### Warnings, marking and instructions

Warnings on unsupervised machinery, residual risks, mandatory marking, instruction languages, and instruction contents.

- [Annex I 1.7.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-5e80cf1f-6256-40de-94c0-d7698f976e8c) · Information and warnings on the machinery
- [Annex I 1.7.1.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-acb2a131-b6db-4121-b117-92ae7d34077f) · Warning devices
- [Annex I 1.7.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-4333afd1-b790-44c4-bc4d-6edeb3d88b49) · Warning of residual risks
- [Annex I 1.7.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-25b55381-d016-4d0c-8756-96e34edf9e17) · Marking of machinery
- [Annex I 1.7.4](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-55fc2b76-ce2b-4ae5-bc8c-3ddcf6e35c39) · Instructions
- [Annex I 1.7.4.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-8a7b4730-0d07-4a02-8b64-9161b08bb7bb) · General principles for the drafting of instructions
- [Annex I 1.7.4.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-d00ec106-0b02-41ce-af92-7d315ccfbd3d) · Contents of the instructions

### Additional provisions for mobility hazards

Definitions, remote controls, travelling and braking, stability in motion, towing, power transmission when present, batteries, signals, and mobile-machinery information.

- [Annex I 3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-f02b5d88-3715-4dcf-a0a6-4c76e03bdbbf) · SUPPLEMENTARY ESSENTIAL HEALTH AND SAFETY REQUIREMENTS TO OFFSET HAZARDS DUE TO THE MOBILITY OF MACHINERY
- [Annex I 3.1.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-c2bbfa79-9061-4acd-a7ca-1ed1ea4a94d5) · Definitions
- [Annex I 3.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-c9166abb-59bc-4cbe-a084-c8ae253f064b) · CONTROL SYSTEMS
- [Annex I 3.3.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-2daf2c6f-8995-4221-a1f8-ab6810566c87) · Control devices
- [Annex I 3.3.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-1c828a13-2562-4c32-8b59-145940adab77) · Starting/moving
- [Annex I 3.3.3](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-e6b40fc5-33b0-4485-85c4-8c7fe476049a) · Travelling function
- [Annex I 3.4.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-fb3d7ce3-375a-4096-8fc7-1542f08b6eeb) · Uncontrolled movements
- [Annex I 3.4.6](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-431563a0-9616-4692-b655-2ec31f218ced) · Towing devices
- [Annex I 3.4.7](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-8ca016fb-4251-4711-8eef-6c702b7afe12) · Transmission of power between self-propelled machinery (or tractor) and recipient machinery
- [Annex I 3.5.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-2004f976-d8b8-4053-8274-67957ca0b7dd) · Batteries
- [Annex I 3.6.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-1721778e-1612-42d3-b703-2d6e5fe7acce) · Signs, signals and warnings
- [Annex I 3.6.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-d5ecb904-42aa-4695-a7f1-cd1471cced1e) · Marking
- [Annex I 3.6.3.1](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-a4c46e12-9ab3-4e1e-9f12-3cb8afc06039) · Vibrations
- [Annex I 3.6.3.2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-36a6476f-2260-468a-8873-96fb05e0bcbd) · Multiple uses

### Declarations, technical files and procedure references

EC declaration and declaration of incorporation, CE mark, listed machinery categories, assembly instructions, technical documentation and internal checks.

- [Annex II 1.A](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-50dd7bf4-380d-4f7e-8dd5-e18292230af1) · A. EC DECLARATION OF CONFORMITY OF THE MACHINERY
- [Annex II 1.B](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-d3326880-1e9d-4567-bd85-9fca21ab7ad1) · B. DECLARATION OF INCORPORATION OF PARTLY COMPLETED MACHINERY
- [Annex II 2](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-1e0a084b-7d43-48d8-b378-e43b6b6d78d4) · CUSTODY
- [Annex III](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-8da1f024-062b-4d79-957b-e306784ab8c8) · CE marking
- [Annex IV](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-493a4a42-2dff-4327-8745-f89bfb1781da) · Categories of machinery to which one of the procedures referred to in Article 12(3) and (4) must be applied
- [Annex VI](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-b06098f5-e80a-42e8-bdd2-4c8c02b394b8) · Assembly instructions for partly completed machinery
- [Annex VII A](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-bf7556e9-c0a5-44ac-8925-d1c8408b561d) · Technical file for machinery
- [Annex VII B](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-851918cc-8704-4ace-ab42-ec56638061ec) · Relevant technical documentation for partly completed machinery
- [Annex VIII](https://publications.europa.eu/resource/cellar/7f7273f4-2d65-11f1-906d-01aa75ed71a1.0007.02/DOC_1#id-986e7fcf-e1b1-41b9-915c-b77e5c7337f3) · Assessment of conformity with internal checks on the manufacture of machinery

## Retrieval notes

- Retrieve Annex I General Principles alongside hazard-specific clauses. Record the intended use, reasonably foreseeable misuse and facts needed for applicability.
- For stopping, retrieve Annex I 3.3.3 together with the relevant 1.2.4 subsections. Section 3.3.3 expressly excludes application of 1.2.4 to the travelling function. Distinguish travel from other machine functions and distinguish remotely controlled machinery from autonomous operation.
- For Article 12, retrieve Annex IV and Annex VIII together. A product nickname such as AGV or AMR does not establish a category or procedure. Request relevant facts about functions and configuration or indicate insufficient information.
- Cite Articles 3 and 5 and Annex I 1.5.1 together when considering electrical risks. Specific EMC or electrical questions outside the indexed evidence should be handled as insufficient information unless the additional instruments are explicitly included.
- Keep this version separate from the new machinery regulation and its transition provisions. The 2026 consolidation date identifies the source snapshot and is distinct from a product's date of placement on the market or putting into service.
