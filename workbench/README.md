# Scenario Workbench (desktop prototype)

A Tauri/Rust desktop workspace for Linux, macOS and Windows, built on Scenario's Python core. It stores projects under `XDG_DATA_HOME/scenario-workbench/projects` (or `~/.local/share/scenario-workbench/projects`), not in this repository. No account or cloud sync is used. The interface follows Omarchy's system language (`~/.config/omarchy/language`) when available, otherwise the process locale, with Swedish and English translations (English fallback). Model system instructions are independent of this interface setting.

## Run

From the Scenario repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
cd workbench
npm install
npm run tauri dev
```

Rust and the Linux WebKitGTK/GTK development libraries are required to build the desktop shell. The app expects the Scenario checkout to remain in place; it calls its Python CLI rather than bundling Python. For model questions it calls a local Ollama server and defaults to `phi3:14b` (which produced a structured response on this machine without EU context); install the model separately or select another compatible local model. At runtime, the EU AI Act switch fetches the European Commission policy overview from the internet; without it, the app does not fetch that page. The source can be too long for a small local model's context or processing timeout: a failed request is displayed as an error rather than a legal conclusion. The local model still runs through Ollama.

## First workflow

1. Create a local project, edit its TOML definition, and save it. A new project begins in `draft` status.
2. Review every statement and source. Only then change `review_status` to `approved`, save and validate. The marker is an acknowledgement, not evidence that the project model is correct.
3. Choose an assumption ID and generate a baseline report or challenge it for a structural comparison. Graph reachability is not causality and the comparison is not a forecast.
4. Ask a local model about the structured brief. The EU AI Act switch optionally retrieves the named policy page for that question; its claims still require human review. It does not certify legal compliance.

The first release is intentionally single-user, local and narrow. It does not package the Python runtime, automate legal classification, support shared workspaces or implement versioned collaboration.
