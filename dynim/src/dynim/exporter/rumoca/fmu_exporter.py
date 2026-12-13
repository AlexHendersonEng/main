from pathlib import Path
from typing import Literal

import rumoca as rm

from dynim.exporter.exporter import Exporter


class FmuExporter(Exporter):
    """Generate an FMI 2.0 or FMI 3.0 model with Rumoca."""

    def __init__(
        self,
        model_file: Path,
        model_name: str,
        fmi_version: Literal["2.0", "3.0"] = "2.0",
        roots: tuple[Path, ...] | None = None,
    ) -> None:
        """Configure the FMI version and source roots for export."""
        if fmi_version not in {"2.0", "3.0"}:
            raise ValueError("Rumoca FMI version must be '2.0' or '3.0'.")

        self.model_file = model_file
        self.model_name = model_name
        self.fmi_version = fmi_version
        self.roots = roots

    def export(self, output_path: Path) -> list[Path]:
        """Generate the configured FMI target."""
        target = f"fmi{self.fmi_version[0]}"
        targets = {available_target.id for available_target in rm.targets()}

        if target not in targets:
            supported = ", ".join(sorted(targets))
            raise ValueError(
                f"Unsupported Rumoca target {target!r}; supported targets: {supported}."
            )

        generated_files = rm.Session().codegen_file(
            self.model_file,
            self.model_name,
            target,
            output_path,
            roots=self.roots,
        )

        return [Path(path) for path in generated_files]
