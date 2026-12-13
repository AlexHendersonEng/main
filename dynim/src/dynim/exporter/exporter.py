from abc import ABC, abstractmethod
from pathlib import Path


class Exporter(ABC):
    """Define the interface for Modelica model exporters."""

    @abstractmethod
    def export(self, output_path: Path) -> list[Path]:
        """Export a model to the requested destination."""
        ...
