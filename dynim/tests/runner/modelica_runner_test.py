from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from dynim.result import Result
from dynim.runner import modelica_runner
from dynim.runner.modelica_runner import ModelicaRunner


def test_run_returns_result_for_requested_time_interval(monkeypatch):
    """Return normalised simulation data from the Modelica package."""
    simulation = MagicMock()
    simulation.names = ("x", "v")
    simulation.time = np.array([2, 3, 5])
    simulation.values = np.array([[1, 0, -1], [0, -1, 0]])
    run = MagicMock(return_value=simulation)
    monkeypatch.setattr(modelica_runner.modelica, "run", run)
    runner = ModelicaRunner(Path("model.mo"), "Example")

    result = runner.run(start_time=2, stop_time=5)

    run.assert_called_once_with(Path("model.mo"), model="Example", start=2, stop=5)
    assert isinstance(result, Result)
    np.testing.assert_array_equal(result.time, [2, 3, 5])
    np.testing.assert_array_equal(result["x"], [1, 0, -1])
    np.testing.assert_array_equal(result["v"], [0, -1, 0])
