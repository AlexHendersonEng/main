from pathlib import Path
from unittest.mock import MagicMock

import pytest

from dynim.exporter import open_modelica
from dynim.exporter.open_modelica import fmu_exporter


def test_fmu_export_uses_constructor_options(monkeypatch, tmp_path):
    """Export an FMU using options supplied when constructing the exporter."""
    model = MagicMock()
    exported_file = tmp_path / "model.fmu"
    model.convertMo2Fmu.return_value = str(exported_file)
    model_system = MagicMock(return_value=model)
    monkeypatch.setattr(fmu_exporter, "ModelicaSystemOMC", model_system)
    exporter = open_modelica.FmuExporter(
        Path("model.mo"),
        "Example",
        version="2.0",
        fmu_type="me_cs",
        include_resources=False,
    )

    files = exporter.export(tmp_path)

    model_system.assert_called_once_with(work_directory=tmp_path)
    model.model.assert_called_once_with(
        model_name="Example", model_file=Path("model.mo"), build=False
    )
    model.convertMo2Fmu.assert_called_once_with(
        version="2.0",
        fmuType="me_cs",
        fileNamePrefix=str(tmp_path / "Example"),
        includeResources=False,
    )
    assert files == [exported_file]


def test_fmu_exporter_rejects_unsupported_fmu_type():
    """Reject invalid FMI interface types during configuration."""
    with pytest.raises(ValueError, match="FMU type must be"):
        open_modelica.FmuExporter(Path("model.mo"), "Example", fmu_type="invalid")
