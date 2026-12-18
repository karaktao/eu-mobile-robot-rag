# Evidence-grounded answers

Run `python start_opencode.py` or open the [hosted demo](https://eu-mobile-robot-rag.streamlit.app/). **Answer & interpretation** sends the question and selected public provisions to OpenCode Go by default. Avoid confidential data. **Sources only** performs local lookup without model requests.

DeepSeek V4.1 Flash drafts an answer and reviews it in a second call. Check the source labels against each original provision. Missing evidence, failed checks or service limits can leave only excerpts or a request for clarification. Selected provisions have labelled rule-based summaries. The reviewer must supply matching phrases for each retained statement and citation. The app checks these phrases against the actual passages and applies additional checks for selected scope limits and exceptions. Matching words alone cannot establish that a claim is correct.

The shared demo allows three model requests per minute and 30 per rolling day per process. A draft and a source check normally use two requests. A second question within a minute can therefore show a retry estimate. Other visitors share this budget. Provider errors and server authentication errors are reported separately.

The following experiments and Appendix D cover the earlier synthesis workflow. Run `app.py` with Ollama and enable **Generate an evidence-grounded answer** to inspect that version.

## Reproduction

Run these from the repository root after installation. Each command writes a new file. The first uses injected responses to check the validator. The others run local inference on archived evidence. These tests isolate synthesis. They do not measure retrieval or certify accuracy.

~~~sh
python -m eval.grounded --output controls.jsonl
python -m eval.grounded --original --model qwen3:4b --output public-ten.jsonl
python -m eval.grounded --model qwen3:4b --output generation-fifty.jsonl
~~~

The [50 additional English questions](generation50.jsonl) reuse the evidence selected for the [ten original questions](../report/evidence/core-2976d92.jsonl). The evidence field identifies the archived case, and the check field gives a review point. A withheld summary may reflect insufficient evidence, a service failure or a failed validation. Inspect the notice before interpreting it.
