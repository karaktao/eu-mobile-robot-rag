# Evidence-grounded answers

Select **Generate an evidence-grounded answer** before submitting an English question. The local app uses Ollama. Start with the technical-file retention example and compare the answer with its linked source. A second pass by the same model checks support and completeness. This cannot guarantee correctness. Missing evidence, failed checks or service limits can leave only the excerpts or the original gap notice. The duration rule has a labelled fallback for the complete retention clause.

The [hosted demo](https://eu-mobile-robot-rag.streamlit.app/) uses public material only. Enabling generation sends the question and public evidence to OpenCode Go for passage selection, writing and review. Do not include confidential information. Leave both checkboxes off for lookup without external inference.

## Reproduction

Run these from the repository root after installation. Each command writes a new file. The first uses injected responses to check the validator. The others run local inference on archived evidence. These tests isolate synthesis. They do not measure retrieval or certify accuracy.

~~~sh
python -m eval.grounded --output controls.jsonl
python -m eval.grounded --original --model qwen3:4b --output public-ten.jsonl
python -m eval.grounded --model qwen3:4b --output generation-fifty.jsonl
~~~

The [50 additional English questions](generation50.jsonl) reuse the evidence selected for the [ten original questions](../report/evidence/core-2976d92.jsonl). The evidence field identifies the archived case, and the check field gives a review point. A withheld summary may reflect insufficient evidence, a service failure or a failed validation. Inspect the notice before interpreting it.
