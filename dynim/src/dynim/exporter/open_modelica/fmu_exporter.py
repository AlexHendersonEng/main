from pathlib import Path
from typing import Literal

from OMPython import ModelicaSystemOMC

from dynim.exporter.exporter import Exporter


class FmuExporter(Exporter):
    """Export Modelica models to Functional Mock-up Units."""

    def __init__(
        self,
        model_file: Path,
        model_name: str,
        version: str = "2.0",
        fmu_type: Literal["me", "cs", "me_cs"] = "me_cs",
        include_resources: bool = True,
    ) -> None:
        """Configure the model and FMI options for export."""

        if fmu_type not in {"me", "cs", "me_cs"}:
            raise ValueError("FMU type must be 'me', 'cs' or 'me_cs'.")

        self.model_file = model_file
        self.model_name = model_name
        self.version = version
        self.fmu_type = fmu_type
        self.include_resources = include_resources

    def export(self, output_path: Path) -> list[Path]:
        """Translate the configured model into an FMU."""
        output_path.mkdir(parents=True, exist_ok=True)
        model = ModelicaSystemOMC(work_directory=output_path)
        model.model(
            model_name=self.model_name,
            model_file=self.model_file,
            build=False,
        )
        exported_file = model.convertMo2Fmu(
            version=self.version,
            fmuType=self.fmu_type,
            fileNamePrefix=str(output_path / self.model_name),
            includeResources=self.include_resources,
        )

        return [Path(str(exported_file))]
