from pathlib import Path

import modelica
import numpy as np

from dynim.result import Result
from dynim.runner.runner import Runner


class ModelicaRunner(Runner):
    """Run and plot a Modelica simulation with the Modelica package."""

    def __init__(self, model_file: Path, model_name: str) -> None:
        """Configure the Modelica model to simulate."""
        self.model_file = model_file
        self.model_name = model_name

    def run(self, start_time: float = 0, stop_time: float = 10) -> Result:
        """Simulate the configured Modelica model and return its results."""
        simulation = modelica.run(
            self.model_file,
            model=self.model_name,
            start=start_time,
            stop=stop_time,
        )
        variables = {
            name: np.asarray(simulation.values[index])
            for index, name in enumerate(simulation.names)
        }

        return Result(np.asarray(simulation.time), variables)
