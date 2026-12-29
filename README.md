# OpenDev Studio

A local browser dashboard for taking a coding task from a plan to an implementation draft and review with Ollama. Assign different models to each role or use one model for all three. Roles run sequentially and later roles see previous drafts in that run.

## Quick start

1. Install Python 3.10+ and start Ollama with a local chat model. Check with `ollama list`. If needed, download one with `ollama pull qwen3:4b`.
2. Extract the folder. On Windows double-click **Start Studio.cmd**. On Linux or macOS run `python3 studio.py`. No pip packages required.
3. Open http://127.0.0.1:8765/ if your browser doesn't open. Select models, choose Full team or one role and run a task. Try “Write a Python function that coalesces overlapping time ranges and include tests for adjacent ranges.”
4. Export Markdown before refreshing or closing the tab. Stop the server with Ctrl+C.

## Limits and privacy

Use a trusted computer and a local model. The dashboard sends your input to Ollama on port 11434. Cloud-backed models may send prompts off-device. Keep secrets out of prompts and exported reports. Other local processes can access the unauthenticated server. Never expose it to the network.

Each task starts fresh. Long inputs and responses may exceed model context or the 500 KB request limit. Allow up to ten minutes per role. Refreshing loses the session and may leave an inference running. This version produces text only. Check suggested code before running it.

## Development

Run `python -m unittest` from the source directory. No model required. For a manual check, run the sample above and verify each role receives prior work, then export the report. Stop Ollama and refresh models to check recovery messaging.

Contributions welcome. Include reproduction steps, OS, model tag and expected behavior with bug reports. Remove private material. For changes, include a focused test and any relevant setup notes.

## 0.1.0

Initial preview with model discovery, per-role model selection, animated activity indicators, sequential handoff and Markdown export. MIT licensed.
