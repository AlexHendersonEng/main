"""Configure the Deep Agents coding agent."""

import os

from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from agentx.config import Settings

# Keep provider credentials out of subprocess environments.
_SHELL_ENVIRONMENT_KEYS = (
    "COMSPEC",
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "TEMP",
    "TMP",
    "WINDIR",
)

_SYSTEM_PROMPT = """\
You are a coding agent working in the provided sandbox workspace.
Use the filesystem tools only for files in that workspace.
Make focused changes, explain what you changed, and ask when a task is unclear.
Use shell commands only when needed; each command requires the user's approval.
Never claim a rejected or failed command succeeded.
"""


def _shell_environment() -> dict[str, str]:
    """Pass only basic runtime variables to local shell commands."""
    return {
        name: os.environ[name] for name in _SHELL_ENVIRONMENT_KEYS if name in os.environ
    }


def build_agent(settings: Settings) -> CompiledStateGraph:
    """Build a locally backed agent with approval required for shell execution."""
    # File tools use this root; shell commands still run unrestricted on the host.
    backend = LocalShellBackend(
        root_dir=settings.workspace,
        env=_shell_environment(),
        inherit_env=False,
    )

    return create_deep_agent(
        model=settings.model,
        backend=backend,
        system_prompt=_SYSTEM_PROMPT,
        interrupt_on={"execute": {"allowed_decisions": ["approve", "reject"]}},
        checkpointer=InMemorySaver(),
    )
