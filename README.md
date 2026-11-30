# Use Python libraries in n8n Cloud with FastAPI

**Step-by-step guide:** [gregale.dev/articles/n8n-cloud-python-libraries-fastapi](https://gregale.dev/articles/n8n-cloud-python-libraries-fastapi).

## Run locally

Create a Python environment and install dependencies:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r demo/requirements.txt
export PDF_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
(cd demo && uvicorn main:app --host 127.0.0.1 --port 8080)
```

After Uvicorn starts, open a second terminal in the repository root, activate the same virtual environment, and set `PDF_API_KEY` to the same locally generated demo key. Then run:

```sh
python smoke.py http://127.0.0.1:8080
```

Stop Uvicorn with Ctrl-C when you’re done, and unset the demo key in both terminals. The smoke test checks the bundled synthetic PDF, exact reversed page order, authentication, and invalid requests.

Deploy from `demo`, then import `workflow.json` into n8n Cloud. Replace both placeholder URLs with the deployed HTTPS origin, and assign a Header Auth credential named for the demo with header `X-API-Key` and its generated app key. This is not a Gregale account token. Keep the workflow inactive until configured and use only synthetic or non-sensitive files. The local endpoint is not directly reachable from n8n Cloud.
