# Agentx

A personal, interactive coding-agent CLI built with the Deep Agents SDK and LangGraph.
The agent works in `.agentx_sandbox/`, separate from the project source.

## Setup

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

1. Copy `.env-example` to `.env`.
2. Add your Google API key; the example already selects a Google Gemini model.
3. Run `uv sync` to install the project and its provider integrations.

The dependencies include OpenAI (also used by Azure OpenAI), Anthropic, Google
Gemini, and Ollama integrations. For another provider, change `AGENT_MODEL` to
`provider:model` and configure its required credentials.

The `.env` file is git-ignored. Keep API keys there; do not put credentials in
`.env-example` or source code.

## Run

Start a chat with:

```powershell
uv run python scripts/main.py
```

Enter `exit` or `quit` to end the chat. The `.agentx_sandbox/` folder is created
on first launch and its contents persist between sessions. The agent can edit
files there and asks before each shell command.

Shell commands run on the host with the sandbox as their working directory.
The folder boundary does not isolate a command from other accessible paths.
