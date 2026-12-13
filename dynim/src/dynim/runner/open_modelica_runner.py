from pathlib import Path

import numpy as np
from OMPython import ModelicaSystemOMC

from dynim.result import Result
from dynim.runner.runner import Runner


def _normalise_library(library: str | Path | tuple[str, str]) -> str | tuple[str, str]:
    """Convert Modelica file paths into absolute forward-slash paths."""

    if isinstance(library, Path):
        return library.resolve().as_posix()

    if isinstance(library, str) and library.lower().endswith(".mo"):
        return Path(library).resolve().as_posix()

    return library


class OpenModelicaRunner(Runner):
    """Run and plot a Modelica simulation with OpenModelica."""

    def __init__(
        self,
        model_file: Path,
        model_name: str,
        libraries: tuple[str | Path | tuple[str, str], ...] = (),
    ) -> None:
        """Configure the OpenModelica model and its dependent libraries."""
        self.model_file = model_file
        self.model_name = model_name
        self.libraries = tuple(_normalise_library(library) for library in libraries)

    def run(self, start_time: float = 0, stop_time: float = 10) -> Result:
        """Simulate the configured Modelica model and return its results."""
        model = ModelicaSystemOMC()
        model.model(
            model_name=self.model_name,
            model_file=self.model_file,
            libraries=list(self.libraries),
        )
        model.setSimulationOptions(startTime=start_time, stopTime=stop_time)
        model.simulate()
        names = model.getSolutions()
        values = model.getSolutions(list(names))
        variables = {
            name: np.asarray(values[index]).reshape(-1)
            for index, name in enumerate(names)
            if name != "time"
        }
        time = np.asarray(values[names.index("time")]).reshape(-1)

        return Result(time, variables)
