# OpenDev Studio

**A local coding workspace with three animated desks.** Ask a Planner to outline a change, an Engineer to draft it and a Reviewer to check it. Read the diff before anything touches your file.

[Windows x64 preview](https://github.com/YeppyDev/OpenDev-Studio/releases/tag/v0.4.0-preview.1) · [First task](#first-task) · [Project walkthrough](#working-with-a-project) · [Report an issue](https://github.com/YeppyDev/OpenDev-Studio/issues/new)

![The OpenDev Studio office with Piper, Kai and June, a sample coding task and project controls](docs/office.png)

## Install

### Windows 10 or 11, x64

1. Download **OpenDev-Studio-0.4.0-preview.1-x64.exe** and **SHA256SUMS.txt** from the [preview release](https://github.com/YeppyDev/OpenDev-Studio/releases/tag/v0.4.0-preview.1). This preview is unsigned. Compare the PowerShell output below with the published checksum before running it. If you cannot verify or trust the installer, use the source instructions instead.
2. Run setup as your normal user. It installs a private Python runtime and Studio in `%LOCALAPPDATA%\Programs\OpenDev Studio`, adds Start menu and desktop shortcuts and offers to start the app.
3. Leave the console open while you work. Press Ctrl+C there to stop the server. Close Studio before updating or uninstalling through Windows Installed apps. Clear history separately to remove browser data. Ollama and models remain installed.

```powershell
Get-FileHash .\OpenDev-Studio-0.4.0-preview.1-x64.exe -Algorithm SHA256
```

### From source on Windows, Linux or macOS

Download and extract the source archive, or clone this repository. Use Python 3.10+ with no extra pip packages. On Windows double-click **Start Studio.cmd**. On Linux and macOS run `python3 studio.py`. Tk is optional on those systems if you pass the project directory on the command line.

## First task

1. Install and start [Ollama](https://ollama.com/download) separately. Check installed models with `ollama list`. If needed, download a local chat model with `ollama pull qwen3:4b`. The three desks can share one model and run sequentially.
2. Open **OpenDev Studio**. The dashboard runs at http://127.0.0.1:8765/. Click **Refresh models**, then **Configure team** to change names, roles, models or system instructions.
3. Choose **Try a sample task** and **Run task**. Watch the first agent plan, the next write code and the last review it. Thinking means waiting for text. Working means streaming an answer.
4. Open an entry in **Task history** to reuse a prompt or follow up. Review the copied context before sending. Long follow-ups keep the last 23,000 characters. Export Markdown before clearing history.

## Working with a project

1. Choose **Open folder** and select a trusted project in the desktop picker. If the picker is unavailable, start with `python studio.py --project "path/to/project"`. Opening a different project clears the current undo stack. Choose the repository root for Git support.
2. Filter the file list and click one target, or use **Draft new file** with a relative path in an existing directory. **View source** shows its current snapshot. Add up to five supporting files with **+ Context**. Re-select the target to reload its contents.
3. For analysis only, turn off **Ask an Engineer to propose a replacement**. For code changes, leave it checked and select a workflow with an Engineer. **Auto assign** uses the first word to route review or planning requests to a specialist and coding requests to the Engineer and Reviewer. With a replacement selected it uses the available Planner, Engineer and Reviewer in that order. It shows the chosen names before sending. Full team uses desk order.
4. Describe a small change, then **Run task**. Read the reviewer feedback and edit the proposed contents as needed. **Edit draft** can also start a manual edit offline. **Review diff** compares against the selected snapshot. Only **Approve & write** saves it. Check the whole diff for unexpected removals. A model can return incomplete or incorrect code. Detach files to return to ordinary chat.
5. **Undo** rolls back the latest Studio write, removing the file if Studio created it. Up to 20 changes are kept in server memory for the current project. Closing or switching projects or stopping Studio loses that stack. External content changes block apply and undo. Keep independent backups and avoid concurrent edits.
6. With Git installed, **Git index diff** compares the selected snapshot against the staged copy, including any changes made before opening Studio. A new file has no index entry. Studio does not stage, commit, push or execute proposed code.

Try a disposable folder with `hello.py` containing `print("hello")`. Ask for a greet function with a name argument. Review the replacement, apply it and use Undo to restore the original.

### Scope

One UTF-8 target per review. The file browser lists up to 3,000 supported files of at most 64,000 bytes each. It skips hidden folders, links, common build outputs and some sensitive filenames. This filter cannot detect all secrets. Use smaller source folders for large projects. Binary Unreal assets are excluded. Source context is capped at 80,000 characters and the model context may be smaller. Keep the project and Studio on a trusted local machine. There is no protection against malicious local processes or concurrent path swaps. Replacing a file can affect filesystem metadata.

![Review of a proposed one-line change before approval](docs/review.png)

## Office play

Choose Tomato, Coffee, Bonus or Donut and tap any desk or its name. The agents flinch, get splashed, celebrate or take a bite. These are browser animations only. They work offline and during inference, do not change tasks, and respect reduced motion. Bonuses have no monetary value.

## Limits and privacy

Use a trusted computer and a local model. The dashboard sends your input to Ollama on port 11434. Cloud-backed models may send prompts off-device. Keep secrets out of prompts and exported reports. Other local processes can access the unauthenticated server. Never expose it to the network.

Each task starts fresh. Long inputs and responses may exceed model context or the 500 KB request limit. Allow up to ten minutes per role. Refreshing may leave an inference running. Completed steps survive a reload when browser storage is available. Interrupted tasks cannot resume automatically.

The most recent 30 tasks, their prompts and replies, and your team configuration are stored unencrypted in the current browser profile at http://127.0.0.1:8765. Use one tab at a time. Anyone with access to this profile or another app served at that origin could read them. Avoid sensitive data. Use **Clear history** to remove saved tasks. Export first if needed. Clearing browser site data also removes team settings. Selected source is sent to the model and may appear in stored replies and exports. Check suggested code before running it.

## Troubleshooting

| Symptom | Try this |
| --- | --- |
| The dashboard does not open | Check the console and open http://127.0.0.1:8765/. Stop any earlier Studio instance using the port. |
| Run task is disabled | Start Ollama, refresh models and ensure each selected desk has an installed model. |
| A proposal is incomplete | Reduce source context or choose a model with a larger context window. Check the diff for missing code. |
| File changed after review | Reload the target and recreate the draft against the new contents. |

## Development

Run `python -m unittest -v` in the repository root. Tests use temporary files and simulated model responses. The screenshots here show the real UI with example responses from a simulated Ollama service.

To build on Linux, install NSIS 3 and run `python3 packaging/build.py`. The script downloads the [Python 3.14.11 embedded x64 distribution](https://www.python.org/downloads/release/python-31411/), checks its published SHA-256 and packages it with its license. You can also pass the downloaded archive path. Output goes to `dist/`. The GitHub workflow runs Python tests on Linux and Windows and tests silent install, startup and uninstall on a clean Windows runner. The interactive picker and live model quality still require manual testing.

Bug reports should include OS, model tag, steps, expected result and actual result. Remove private paths, prompts and code. For pull requests include a focused test. See [LICENSE](LICENSE) for MIT terms. Python and Ollama retain their own licenses.

## 0.4.0 preview 1

Per-user Windows setup, first-run guidance, responsive project and task layout, installation checks and illustrated walkthrough.

## 0.3.0 preview

Project folders, role-based routing, Git comparison, approval and undo, plus four local desk interactions.

## 0.2.0 preview

Animated pixel office, streamed responses, editable agents, local history and follow-ups. Requires a modern browser with TextDecoderStream. The existing JSON /run endpoint remains available.

## 0.1.0

Initial preview with model discovery, per-role model selection, animated activity indicators, sequential handoff and Markdown export. MIT licensed.
