# Streamlit Community Cloud demo

Select the repository karaktao/eu-mobile-robot-rag, branch codex/streamlit-demo, entry point cloud_app.py and Python 3.13. Dependencies are installed from requirements.txt. Use the main branch for the original local application and report.

The public demo uses Extended (75 provisions). It runs source lookup and targeted rules without Ollama or secrets. Queries that need a model return ranked sources when selection is disabled or unavailable. The results are separate from the paper's local experiments.

## Optional English answers

Select **Generate an evidence-grounded answer** before submitting a question. The app sends only the question and public evidence to OpenCode Go. Jev can select passages. DeepSeek V4.1 Flash writes and reviews English summaries in two separate calls. The checks cannot guarantee correctness. The default search remains local. At the shared call limit, requests can return excerpts alone. A matching technical-file duration clause can also yield a labelled rule-based summary if the provider fails.

## Optional OpenCode Go selection

Use Streamlit's app secrets editor to set the top-level OPENCODE_API_KEY string. Never add keys to source files or commit secrets.toml. Leave it unset for lookup-only hosting. Use a dedicated key and restrict access before enabling external inference. Check provider billing limits and disable balance overages. The per-process limit (three calls per minute and 30 per rolling day) resets on restart and cannot enforce an account-wide budget.

The opt-in control sends the question and public passage candidates to OpenCode Go's System One endpoint. Only recognised selections can display excerpts. The live service uses Jev 1.14 when a valid key is configured. A malformed response, a timeout or an expired key falls back to local search.

For a local check, run the following from the repository root in an environment installed from requirements.txt.

~~~sh
python -m pytest -q tests/test_cloud.py
python -m streamlit run cloud_app.py --server.address 127.0.0.1
~~~
