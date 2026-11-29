"""Load runtime settings for the Agentx coding agent."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """Hold the model and workspace settings for one agent session."""

    model: str
    workspace: Path


def load_settings(project_root: Path = PROJECT_ROOT) -> Settings:
    """Load the model and sandbox path from the project environment."""
    root = project_root.resolve()
    # Load credentials from the project, independent of the launch directory.
    load_dotenv(root / ".env")
    model = os.environ.get("AGENT_MODEL", "").strip()

    if not model:
        raise ValueError(
            f"Set AGENT_MODEL in {root / '.env'} using provider:model format."
        )

    provider, separator, model_name = model.partition(":")

    if not separator or not provider.strip() or not model_name.strip():
        raise ValueError("AGENT_MODEL must use provider:model format.")

    return Settings(model=model, workspace=root / ".agentx_sandbox")
