"""Launch the interactive Agentx coding-agent session."""

import sys

from agentx.agent import build_agent
from agentx.cli import run_chat
from agentx.config import load_settings


def main() -> int:
    """Load settings and run the interactive agent."""
    try:
        settings = load_settings()

    except ValueError as error:
        print(error, file=sys.stderr)

        return 2

    settings.workspace.mkdir(parents=True, exist_ok=True)
    run_chat(build_agent(settings))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
