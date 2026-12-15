# Streamlit Community Cloud demo

Select the repository karaktao/eu-mobile-robot-rag, branch codex/streamlit-demo, entry point cloud_app.py and Python 3.13. Dependencies are installed from requirements.txt. Use the main branch for the original local application and report.

The public demo uses Extended (75 provisions). It runs source lookup and targeted rules without Ollama or secrets. Queries that need a model return ranked sources when selection is disabled or unavailable. The results are separate from the paper's local experiments.

## Optional OpenCode Go selection

Use Streamlit's app secrets editor to set the top-level OPENCODE_API_KEY string. Never add keys to source files or commit secrets.toml. Leave it unset for lookup-only hosting. Use a dedicated key and restrict access before enabling external inference. Check provider billing limits and disable balance overages. The per-process limit (three calls per minute and 30 per rolling day) resets on restart and cannot enforce an account-wide budget.

The opt-in control sends the question and public passage candidates to OpenCode Go's System One endpoint. Only recognised selections can display excerpts. The provider integration requires a valid key for live verification. A malformed response, a timeout or an expired key falls back to local search.

For a local check, run the following from the repository root in an environment installed from requirements.txt.

~~~sh
python -m pytest -q tests/test_cloud.py
python -m streamlit run cloud_app.py --server.address 127.0.0.1
~~~
