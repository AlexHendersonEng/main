from pathlib import Path

import numpy as np
from OMPython import ModelicaSystemOMC

from dynim.result import Result
from dynim.runner.runner import Runner


class OpenModelicaRunner(Runner):
    """Run and plot a Modelica simulation with OpenModelica."""

    def __init__(self, model_file: Path, model_name: str) -> None:
        """Configure the OpenModelica model to simulate."""
        self.model_file = model_file
        self.model_name = model_name

    def run(self, start_time: float = 0, stop_time: float = 10) -> Result:
        """Simulate the configured Modelica model and return its results."""
        model = ModelicaSystemOMC()
        model.model(model_name=self.model_name, model_file=self.model_file)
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
