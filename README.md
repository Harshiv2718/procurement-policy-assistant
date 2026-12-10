# Procurement Policy Assistant

A React and Python portfolio application for reviewing purchase requests against a fictional five-clause CAD purchasing policy. The browser sends structured requests to a local REST API. The API returns the applicable policy wording and evidence still needed for human review.

## Run

Use Python 3.10 or later. No Python packages, npm install, account or API key are needed for the checklist. Run these commands in the unzipped project folder.

```sh
python server.py
```

Open http://127.0.0.1:8000 and load **New software subscription**. Check the CAD 7,800 request. Clauses P2 and P4 flag the missing second quote and privacy reference. Change the quote count to 2 and enter a fictional privacy review reference. Check again to see **Ready for human review**. This status reflects requester-supplied information. A person must verify the supporting records and authorize any spending.

## Optional local LLM

Install Ollama, start its local service, and run `ollama pull qwen2.5:3b`. To choose another installed model, set `OLLAMA_MODEL` when starting the Python server. Under **Ask the local language model**, try “How many supplier quotes are required for a CAD 7,800 request?” Check the suggested clause against the displayed sample policy.

The server sends a question and the five public sample clauses to the local Ollama chat endpoint. A JSON schema limits the model to a single clause identifier or an unsupported response. The server quotes the selected clause directly from the policy. The model can select the wrong clause, so the UI calls the result a suggestion. Model suggestions cannot change the checklist. The checklist stays available when the model service is offline.

## Verification

```sh
python -m unittest discover -s tests -v
```

Tests cover monetary boundaries, missing evidence, citation text, a complete HTTP review workflow, model response validation, unsupported requests and provider failure. Model contract tests use controlled responses. They do not measure live model accuracy.

## Files

- `policy.py` — sample policy and deterministic checklist
- `assistant.py` — optional local model adapter
- `server.py` — loopback HTTP server and static assets
- `web/` — React interface, local vendor scripts and license
- `tests/` — regression and integration checks

This local demo uses synthetic examples and stores no purchase requests. Enter fictional data only. React and React DOM are distributed under the MIT license. Vendored browser scripts come from the WordPress 6.7.2 distribution.
