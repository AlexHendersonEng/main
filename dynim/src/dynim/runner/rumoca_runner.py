from pathlib import Path

import numpy as np
import rumoca as rm

from dynim.result import Result
from dynim.runner.runner import Runner


class RumocaRunner(Runner):
    """Run and plot a Modelica simulation with Rumoca."""

    def __init__(self, model_file: Path, model_name: str) -> None:
        """Configure the Rumoca model to simulate."""
        self.model_file = model_file
        self.model_name = model_name

    def run(self, start_time: float = 0, stop_time: float = 10) -> Result:
        """Simulate the configured Modelica model and return its results."""
        session = rm.Session()
        model = session.load(self.model_file, model=self.model_name)
        simulation = model.simulate(t=(start_time, stop_time))
        values = simulation.to_numpy(names=simulation.names)
        variables = {
            name: np.asarray(values[index])
            for index, name in enumerate(simulation.names)
        }

        return Result(np.asarray(simulation.time), variables)
