# EU Mobile Robot Regulations

A local retrieval-augmented generation (RAG) prototype for English questions about selected EU provisions relevant to warehouse automated guided vehicles (AGVs) and autonomous mobile robots (AMRs). The Streamlit interface displays source excerpts or rule-based comparisons alongside citations. The source panel shows the archived provision, its version, and a link to the official publication.

The prototype supports regulatory research and demonstration. Its corpus and applicability checks cover selected scenarios. Review the cited provision and the product facts before using a result to make a compliance decision.

The shared interface opens in **Answer & interpretation** mode. OpenCode Go receives your English question and public evidence for writing and review. Select **Sources only** before asking to avoid external inference. See [instructions and evaluation](eval/answers.md).

## Semester project

[Open the live search platform](https://eu-mobile-robot-rag.streamlit.app/) Â· [View the hosted implementation](https://github.com/karaktao/eu-mobile-robot-rag/tree/codex/streamlit-demo)

Choose a sample question to inspect the cited source text. The demonstration searches the 75 Extended provisions. The main experiments in Chapter 5 used the local application with synthesis off.

Read the [PDF report](report/semester-project-report.pdf), [editable report](report/semester-project-report.docx) or [English Markdown](report/semester-project-report-en.md). The implementation evaluated on 15 December 2026 is [2976d92](https://github.com/karaktao/rag/tree/2976d924c11c57667c288693b3ec9c7cb1e883a8).

The retrieval modules and public indexes retain the evaluated baseline. Appendix D describes the optional generation step. The historical exploratory dataset here contains its 26 English cases. The public demo runs on 75 provisions in Extended. The [ten-case recheck](report/evidence/core-2976d92.jsonl) includes answers and source links. The [English evaluation CSV](report/evidence/english-evaluation-2976d92.csv) contains 350 measurements of 200 questions on the separate Full index. The revised system retrieved every target in the first five results for 128/130 development and 39/45 held-out questions with targets. These counts measure retrieval coverage. Sections 5.5 and 5.6 discuss answer omissions and off-topic responses.

See [cloud deployment](https://github.com/karaktao/eu-mobile-robot-rag/blob/codex/streamlit-demo/CLOUD.md) for the hosted version.

## Quick start on Windows

Use PowerShell, Git, and Python 3.13. The verified environment uses Python 3.13.14 and the versions in [requirements-lock.txt](requirements-lock.txt).

```powershell
git clone --config core.autocrlf=false https://github.com/karaktao/eu-mobile-robot-rag.git
Set-Location eu-mobile-robot-rag

py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

.\.venv\Scripts\python.exe start_opencode.py
```

The shared interface uses the same 75 provisions as the hosted demo. The server reads OPENCODE_API_KEY from Streamlit secrets or the environment. Without a project secrets file or environment key, the local launcher uses the OpenCode CLI's opencode-go API credential. Restart after changing credentials. Never commit keys.

## Reproduce the local research application

For the original experiments, install [Ollama](https://ollama.com/) and run these commands separately.

```powershell
ollama pull qwen3:4b
.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless true
```

Open [the local app](http://127.0.0.1:8501). The main branch configuration binds Streamlit to the loopback interface. Ollama must be running at `127.0.0.1:11434`. If it is not already running, start `ollama serve` in a separate terminal before pulling the model or launching the app.

Run commands from the repository root so the application can load its corpus, configuration, and stylesheet. The clone option preserves the source snapshots byte for byte on Windows so their pinned SHA-256 checks also pass when rebuilding the corpus. If dependencies and the model have already been downloaded, local retrieval, inference, and reading archived text can run offline. Opening the official source links requires a connection. To disable Ollama cloud features, set `OLLAMA_NO_CLOUD=1` in the environment that starts the Ollama service.

### Try a question

1. Select **Extended** and ask: *Under Directive 2006/42/EC Annex VII A, for how long must the technical file be available?*
2. Open the citation to highlight the excerpt in the **Source text** panel. The panel shows the provision identifier and consolidated version.
3. Ask *What does Regulation (EU) 2023/1230 say?* to see how the app explains that requested legislation falls outside the selected index.

The command-line interface can retrieve provisions without Ollama. Some `ask` queries use rules and others use the model.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m rag_app.cli retrieve --profile machinery "2006/42/EC Annex I 3.3.3"
.\.venv\Scripts\python.exe -X utf8 -m rag_app.cli ask --profile extended "Under Annex I General Principles, how does the risk assessment address intended use and foreseeable misuse?"
```

## Corpus and configuration

| Corpus | Searchable records | Coverage |
|---|---:|---|
| `machinery` | 61 | Selected provisions from Machinery Directive 2006/42/EC. |
| `extended` | 75 | The same machinery provisions plus 14 provisions from the EMC Directive 2014/30/EU and the Low Voltage Directive 2014/35/EU. |
| `full` | 1,575 | Extended plus 283 records from Regulation (EU) 2023/1230, 17 checked standard excerpts and 1,200 English reference records in the local build. |

The two base profiles use the 30 May 2026 English consolidations. Only the optional full profile indexes the archived 27 July 2026 regulation snapshot. See the [corpus documentation](corpus/README.md) for original sources and local OCR setup. The archive, licensed PDFs, OCR caches and generated library stay local. The full profile requires a separately supplied archive.

For the local profile, follow the Windows installation steps in the corpus documentation, then run these commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -X utf8 corpus/build_materials.py --workers 4
ollama pull all-minilm:22m
.\.venv\Scripts\python.exe -X utf8 -m rag_app.semantic
.\.venv\Scripts\python.exe -X utf8 -m eval.english_retrieval
.\.venv\Scripts\python.exe -X utf8 -m eval.smoke_library
```

Select **Regulations & local standards library** in Streamlit or use `--profile full`. For example, search for `ISO 3691-4:2023 Â§4.8.2.4` to see both checked pages. Use `ISO 3691-4 Table A.1 case 10b` to inspect the rotated source. The [24-question ranking comparison](eval/english_retrieval.txt) evaluates specific clauses or physical pages.

English is the supported query language. Original files remain available in the archive. Chinese documents and French sections of the pinned bilingual editions are excluded from search. The full profile uses exact references first, then BM25 and local MiniLM embeddings with reciprocal rank fusion and heading weights. The vector cache in `corpus/.local/english-v1.npz` contains content hashes and embeddings. Rebuild it after ingestion. Unchanged windows are reused if the local model digest matches. Search falls back to BM25 if local embeddings are unavailable. Keep the index private alongside the source PDFs.

Scope and edition checks run before answering. Standard excerpts and reference pages remain local. Product decisions, incomplete ranges and cross-source comparisons may return partial results. The source panel shows the physical page or legal clause. Inspect it before relying on an answer.


| Environment variable | Default | Purpose |
|---|---|---|
| `CORPUS_PROFILE` | automatic | Full when the local library exists, otherwise extended. An explicit setting takes precedence. |
| `RAG_SEARCH` | `hybrid` | Use `bm25` for lexical-only ranking. |
| `LLM_BACKEND` | `ollama` | Select `ollama` or `api`. |
| `LLM_MODEL` | `qwen3:4b` in Ollama mode | Model identifier. Set an explicit model in API mode. |
| `TOP_K` | `5` | Base ranking cut-off. Linked provisions can extend the candidate list. Accepts integers from 1 through 8. |

Set variables in the shell that launches the app. [.env.example](.env.example) lists the available settings.

### Optional cloud API backend

Set `LLM_BACKEND=api`, `LLM_MODEL`, `API_BASE_URL` (including `/v1` if required), and `API_KEY` in the launch environment. The endpoint must support OpenAI-compatible chat completions with structured responses. `API_JSON_MODE` defaults to `schema`. Use `object` for providers that support JSON objects only. In this mode, the application sends the question and selected evidence to the configured endpoint. The evaluation reported below used local Ollama.

## How it works

The same answer service supports the web app, CLI, and evaluation runner. Retrieval normalises regulation and provision references, ranks provisions with exact lookup and BM25, and can retain linked provisions. After checking corpus coverage and retrieved evidence, the service either returns a rule-based result for a supported applicability question or selects source passages using targeted rules or the local model. The answer service validates model-selected passage identifiers against the supplied evidence. The interface renders the corresponding archived text.

| Location | Role |
|---|---|
| [app.py](app.py), [ui.css](ui.css) | Streamlit search, result display, and source panel. |
| [rag_app/](rag_app/) | Retrieval, scope checks, answer construction, provider adapters, and CLI. |
| [corpus/](corpus/) | Pinned EUR-Lex snapshots, prepared indexes, and rebuild scripts. |
| [eval/](eval/), [tests/](tests/) | Reference questions, evaluation runners, and automated checks. |
| [report/](report/) | Project reports, figures, and the archived evidence used in the report. |

## Verify and reproduce

The public snapshot passed 103 automated tests. Twelve checks requiring local data or optional resources were skipped. Use Extended to reproduce the public demonstration.

Run the software tests and the local model integration smoke test:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eval.smoke_ui
```

The smoke test checks an Ollama-backed answer, citation selection, and the missing-legislation response with the Python process restricted to loopback networking.

To reproduce the English evaluation, create fresh output paths:

```powershell
New-Item -ItemType Directory -Path runs -Force | Out-Null
$runStamp = Get-Date -Format 'yyyyMMdd-HHmmss'

.\.venv\Scripts\python.exe -m eval.run --profile extended --retrieve-only --output "runs/retrieval-$runStamp.jsonl"
.\.venv\Scripts\python.exe -m eval.run --profile extended --backend ollama --model qwen3:4b --output "runs/baseline-$runStamp.jsonl"
.\.venv\Scripts\python.exe -m eval.corpus_qa_30 --english-only --output "runs/exploratory-english-$runStamp.jsonl"
```

Use `--question Q05` with `eval.run` or `--question T05` with `eval.corpus_qa_30` to run a single case. The retrieval-only run measures expected provision coverage. Use the reference requirements and archived passages to review answer completeness and citation support. A matching response state or source reference does not by itself establish answer completeness.

The prepared indexes are included in Git. For a reproducibility check, rebuild them from the archived snapshots:

```powershell
.\.venv\Scripts\python.exe -B corpus/build_machinery_corpus.py
.\.venv\Scripts\python.exe -B corpus/build_electrical_emc_corpus.py
```

If a rebuild reports a snapshot hash mismatch on Windows, check the checkout's line endings with `git ls-files --eol -- corpus/sources`. Use a fresh clone with `--config core.autocrlf=false` if Git changed the archived XHTML to CRLF.

## Evaluation evidence and limitations

See the [English-only upgrade evaluation](eval/english-upgrade.md) for the earlier English build, paired UI checks, retrieval results and unresolved cases.

The [evidence index](report/evidence/README.md) describes the English records available for inspection. See [Appendix B](report/semester-project-report-en.md#appendix-b-earlier-exploratory-studies) for historical results, including the earlier multilingual experiments. The original multilingual question bank remains in the development repository. The public snapshot excludes the licensed PDFs, OCR outputs, vector cache and private Full evaluation logs. Tests requiring those files are skipped on a public checkout.
