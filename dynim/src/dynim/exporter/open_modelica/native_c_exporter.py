from pathlib import Path

from OMPython import ModelicaSystemOMC

from dynim.exporter.exporter import Exporter


class NativeCExporter(Exporter):
    """Export Modelica models as native C source and an executable."""

    def __init__(
        self,
        model_file: Path,
        model_name: str,
        variable_filter: str | None = None,
    ) -> None:
        """Configure the model and variable filter for export."""
        self.model_file = model_file
        self.model_name = model_name
        self.variable_filter = variable_filter

    def export(self, output_path: Path) -> list[Path]:
        """Build the model's native C sources and executable."""
        output_path.mkdir(parents=True, exist_ok=True)
        model = ModelicaSystemOMC(work_directory=output_path)
        model.model(
            model_name=self.model_name,
            model_file=self.model_file,
            variable_filter=self.variable_filter,
            build=True,
        )

        return sorted(path for path in output_path.rglob("*") if path.is_file())
