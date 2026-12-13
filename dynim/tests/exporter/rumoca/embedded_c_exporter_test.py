from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from dynim.exporter import rumoca
from dynim.exporter.rumoca import embedded_c_exporter


def test_embedded_c_export_uses_backend_target(monkeypatch, tmp_path):
    """Generate embedded C files using Rumoca's Galec target."""
    generated_files = [tmp_path / "model.c", tmp_path / "model.h"]
    session = MagicMock()
    session.codegen_file.return_value = [str(path) for path in generated_files]
    monkeypatch.setattr(
        embedded_c_exporter.rm,
        "targets",
        lambda: [SimpleNamespace(id="embedded-c-galec")],
    )
    monkeypatch.setattr(embedded_c_exporter.rm, "Session", lambda: session)
    exporter = rumoca.EmbeddedCExporter(Path("model.mo"), "Example")
    output_path = tmp_path / "generated"

    files = exporter.export(output_path)

    session.codegen_file.assert_called_once_with(
        Path("model.mo"),
        "Example",
        "embedded-c-galec",
        output_path,
        roots=None,
    )
    assert files == generated_files
