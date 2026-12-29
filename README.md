# OpenDev Studio 0.3.0 preview

A local browser dashboard for taking a coding task from a plan to an implementation draft and review with Ollama. Assign different models to each role or use one model for all three. Roles run sequentially and later roles see previous drafts in that run.

## Quick start

1. Install Python 3.10+ and start Ollama with a local chat model. Check with `ollama list`. If needed, download one with `ollama pull qwen3:4b`.
2. Extract the folder. On Windows double-click **Start Studio.cmd**. On Linux or macOS run `python3 studio.py`. No pip packages required.
3. Open http://127.0.0.1:8765/ if your browser doesn't open. Select models, choose Full team or one role and run a task. Try “Write a Python function that coalesces overlapping time ranges and include tests for adjacent ranges.”
4. Use **Configure team** to rename each agent, choose its model and role, or override its instructions. Wait for the desk to move from Thinking (waiting for text) to Working (streaming). Progress counts finished steps.
5. Open a history entry to reuse a prompt or follow up with the previous replies included. Review the copied context before sending. Long follow-ups keep the last 23,000 characters. Stop the server with Ctrl+C.

## Working with a project

1. Choose **Open folder** and select a trusted project in the desktop picker. If Tk is unavailable, start with `python studio.py --project "path/to/project"`. Opening a different project clears the current undo stack. Choose the repository root for Git support.
2. Filter the file list and click one target, or use **Draft new file** with a relative path in an existing directory. **View source** shows its current snapshot. Add up to five supporting files with **+ Context**. Re-select the target to reload its contents.
3. For analysis only, turn off **Ask an Engineer to propose a replacement**. For code changes, leave it checked and select a workflow with an Engineer. **Auto assign** uses the first word to route review or planning requests to a specialist and coding requests to the Engineer and Reviewer. With a replacement selected it uses the available Planner, Engineer and Reviewer in that order. It shows the chosen names before sending. Full team uses desk order.
4. Describe a small change, then **Run task**. Read the reviewer feedback and edit the proposed contents as needed. **Edit draft** can also start a manual edit offline. **Review diff** compares against the selected snapshot. Only **Approve & write** saves it. Check the whole diff for unexpected removals. A model can return incomplete or incorrect code. Detach files to return to ordinary chat.
5. **Undo** rolls back the latest Studio write, removing the file if Studio created it. Up to 20 changes are kept in server memory for the current project. Closing or switching projects or stopping Studio loses that stack. External content changes block apply and undo. Keep independent backups and avoid concurrent edits.
6. With Git installed, **Git index diff** compares the selected snapshot against the staged copy, including any changes made before opening Studio. A new file has no index entry. Studio does not stage, commit, push or execute proposed code.

Try a disposable folder with `hello.py` containing `print("hello")`. Ask for a greet function with a name argument. Review the replacement, apply it and use Undo to restore the original.

### Scope

One UTF-8 target per review. The file browser lists up to 3,000 supported files up to 64,000 bytes each. It skips hidden folders, links, common build outputs and some sensitive filenames. This filter cannot detect all secrets. Use smaller source folders for large projects. Binary Unreal assets are excluded. Source context is capped at 80,000 characters and the model context may be smaller. Keep the project and Studio on a trusted local machine. There is no protection against malicious local processes or concurrent path swaps. Replacing a file can affect filesystem metadata.

## Office play

Choose Tomato, Coffee, Bonus or Donut and tap any desk or its name. The agents flinch, get splashed, celebrate or take a bite. These are browser animations only. They work offline and during inference, do not change tasks, and respect reduced motion. Bonuses have no monetary value.

## Limits and privacy

Use a trusted computer and a local model. The dashboard sends your input to Ollama on port 11434. Cloud-backed models may send prompts off-device. Keep secrets out of prompts and exported reports. Other local processes can access the unauthenticated server. Never expose it to the network.

Each task starts fresh. Long inputs and responses may exceed model context or the 500 KB request limit. Allow up to ten minutes per role. Refreshing may leave an inference running. Completed steps survive a reload when browser storage is available. Interrupted tasks cannot resume automatically.

The most recent 30 tasks, their prompts and replies, and your team configuration are stored unencrypted in the current browser profile at http://127.0.0.1:8765. Use one tab at a time. Anyone with access to this profile or another app served at that origin could read them. Avoid sensitive data. Use **Clear history** to remove saved tasks. Export first if needed. Clearing browser site data also removes team settings. Selected source is sent to the model and may appear in stored replies and exports. Check suggested code before running it.

## Development

Run `python -m unittest` from the source directory. No model required. For a manual check, run the sample above and verify each role receives prior work, then export the report. Stop Ollama and refresh models to check recovery messaging.

Contributions welcome. Include reproduction steps, OS, model tag and expected behavior with bug reports. Remove private material. For changes, include a focused test and any relevant setup notes.

## 0.3.0 preview

Project folders, role-based routing, Git comparison, approval and undo, plus four local desk interactions.

## 0.2.0 preview

Animated pixel office, streamed responses, editable agents, local history and follow-ups. Requires a modern browser with TextDecoderStream. The existing JSON /run endpoint remains available.

## 0.1.0

Initial preview with model discovery, per-role model selection, animated activity indicators, sequential handoff and Markdown export. MIT licensed.
