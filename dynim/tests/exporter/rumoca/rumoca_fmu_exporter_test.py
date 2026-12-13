from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from dynim.exporter import rumoca
from dynim.exporter.rumoca import fmu_exporter


def test_fmu_export_uses_configured_fmi_version(monkeypatch, tmp_path):
    """Use the configured FMI version's Rumoca target."""
    generated_file = tmp_path / "modelDescription.xml"
    session = MagicMock()
    session.codegen_file.return_value = [str(generated_file)]
    monkeypatch.setattr(
        fmu_exporter.rm,
        "targets",
        lambda: [SimpleNamespace(id="fmi3")],
    )
    monkeypatch.setattr(fmu_exporter.rm, "Session", lambda: session)
    exporter = rumoca.FmuExporter(Path("model.mo"), "Example", fmi_version="3.0")
    output_path = tmp_path / "generated"

    files = exporter.export(output_path)

    session.codegen_file.assert_called_once_with(
        Path("model.mo"),
        "Example",
        "fmi3",
        output_path,
        roots=None,
    )
    assert files == [generated_file]


def test_fmu_exporter_rejects_unsupported_version():
    """Reject FMI versions unsupported by Rumoca."""
    with pytest.raises(ValueError, match="Rumoca FMI version"):
        rumoca.FmuExporter(Path("model.mo"), "Example", fmi_version="4.0")
