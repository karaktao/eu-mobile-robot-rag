# Streamlit Community Cloud demo

Select the repository and branch containing the deployment files. Use cloud_app.py as the entry point and Python 3.13. Keep requirements.txt and requirements-lock.txt in the project root. If the local configuration sets server.address to 127.0.0.1, remove that setting in the deployment copy. Set up the app secrets in the hosting dashboard after deployment.

The public demo uses Extended (75 provisions). It runs source lookup and targeted rules without Ollama or secrets. The results are separate from the paper's local experiments.

**Answer & interpretation** sends the question and public evidence to OpenCode Go by default. DeepSeek V4.1 Flash writes and reviews English answers in two calls. Check source labels against the full provisions. Choose **Sources only** before submitting to avoid external inference.

Use Streamlit's app secrets editor to set the top-level OPENCODE_API_KEY string. Never add keys to source files or commit secrets.toml. Leave it unset for lookup-only hosting. Use a dedicated key and restrict access before enabling external inference. Check provider billing limits and disable balance overages. The app does not impose a rate or daily request cap. Every visitor can consume the configured account’s quota. Manage costs and access with the provider and hosting settings.

For a local check, run the following from the repository root in an environment installed from requirements.txt.

~~~sh
python -m pytest -q tests/test_cloud.py
python start_opencode.py
~~~
