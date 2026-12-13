from pathlib import Path

import rumoca as rm

from dynim.exporter.exporter import Exporter


class EmbeddedCExporter(Exporter):
    """Generate embedded C code with Rumoca's Galec target."""

    def __init__(
        self,
        model_file: Path,
        model_name: str,
        roots: tuple[Path, ...] | None = None,
    ) -> None:
        """Configure an embedded C export."""
        self.model_file = model_file
        self.model_name = model_name
        self.roots = roots

    def export(self, output_path: Path) -> list[Path]:
        """Generate embedded C files using Rumoca's Galec target."""
        target = "embedded-c-galec"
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
