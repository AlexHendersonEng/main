"""Tests for Agentx environment and workspace configuration."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentx.config import PROJECT_ROOT, load_settings


class LoadSettingsTest(unittest.TestCase):
    """Check configuration loading without external credentials."""

    def test_loads_model_and_provider_key_from_dotenv(self) -> None:
        """Load model and key values from the project .env file."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            (project_root / ".env").write_text(
                "AGENT_MODEL=example:model\nPROVIDER_API_KEY=example-token\n",
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                settings = load_settings(project_root)

                self.assertEqual(settings.model, "example:model")
                self.assertEqual(
                    settings.workspace,
                    project_root / ".agentx_sandbox",
                )
                self.assertEqual(os.environ["PROVIDER_API_KEY"], "example-token")

    def test_default_workspace_is_under_project_root(self) -> None:
        """Resolve the default sandbox next to the project configuration."""
        with patch.dict(os.environ, {"AGENT_MODEL": "example:model"}):
            settings = load_settings()

        self.assertEqual(settings.workspace, PROJECT_ROOT / ".agentx_sandbox")

    def test_requires_a_provider_model_pair(self) -> None:
        """Report a setup hint when the model is missing."""
        with (
            tempfile.TemporaryDirectory() as temporary_directory,
            patch.dict(os.environ, {}, clear=True),
            self.assertRaisesRegex(ValueError, "AGENT_MODEL"),
        ):
            load_settings(Path(temporary_directory))

    def test_rejects_model_without_provider(self) -> None:
        """Reject model values that do not name a provider."""
        with (
            tempfile.TemporaryDirectory() as temporary_directory,
            patch.dict(os.environ, {"AGENT_MODEL": "example-model"}, clear=True),
            self.assertRaisesRegex(ValueError, "provider:model"),
        ):
            load_settings(Path(temporary_directory))

    def test_rejects_incomplete_provider_model_pair(self) -> None:
        """Reject a provider or model name that is missing."""
        with (
            tempfile.TemporaryDirectory() as temporary_directory,
            patch.dict(os.environ, {"AGENT_MODEL": "provider:"}, clear=True),
            self.assertRaisesRegex(ValueError, "provider:model"),
        ):
            load_settings(Path(temporary_directory))
