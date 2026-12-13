from pathlib import Path
from unittest.mock import MagicMock

from dynim.exporter import open_modelica
from dynim.exporter.open_modelica import native_c_exporter


def test_native_c_export_uses_constructor_variable_filter(monkeypatch, tmp_path):
    """Build native C outputs using the configured variable filter."""
    model = MagicMock()
    model_system = MagicMock(return_value=model)
    monkeypatch.setattr(native_c_exporter, "ModelicaSystemOMC", model_system)
    output_path = tmp_path / "native"
    output_path.mkdir()
    source_file = output_path / "Example.c"
    source_file.write_text("generated", encoding="utf-8")
    exporter = open_modelica.NativeCExporter(
        Path("model.mo"),
        "Example",
        variable_filter="x|v",
    )

    files = exporter.export(output_path)

    model_system.assert_called_once_with(work_directory=output_path)
    model.model.assert_called_once_with(
        model_name="Example",
        model_file=Path("model.mo"),
        variable_filter="x|v",
        build=True,
    )
    assert files == [source_file]
