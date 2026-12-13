from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from dynim.result import Result
from dynim.runner import rumoca_runner
from dynim.runner.rumoca_runner import RumocaRunner


def test_run_returns_result_for_requested_time_interval(monkeypatch):
    """Return normalised simulation data from Rumoca."""
    simulation = MagicMock()
    simulation.names = ("x", "v")
    simulation.time = np.array([2, 3, 5])
    simulation.to_numpy.return_value = np.array([[1, 0, -1], [0, -1, 0]])
    model = MagicMock()
    model.simulate.return_value = simulation
    session = MagicMock()
    session.load.return_value = model
    monkeypatch.setattr(rumoca_runner.rm, "Session", lambda: session)
    runner = RumocaRunner(Path("model.mo"), "Example")

    result = runner.run(start_time=2, stop_time=5)

    session.load.assert_called_once_with(Path("model.mo"), model="Example")
    model.simulate.assert_called_once_with(t=(2, 5))
    assert isinstance(result, Result)
    np.testing.assert_array_equal(result.time, [2, 3, 5])
    np.testing.assert_array_equal(result["x"], [1, 0, -1])
    np.testing.assert_array_equal(result["v"], [0, -1, 0])
