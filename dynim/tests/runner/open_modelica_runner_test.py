from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from dynim.result import Result
from dynim.runner import open_modelica_runner
from dynim.runner.open_modelica_runner import OpenModelicaRunner


def test_run_returns_result_for_requested_time_interval(monkeypatch, tmp_path):
    """Return normalised simulation data from OpenModelica."""
    model = MagicMock()
    model.getSolutions.side_effect = [
        ("time", "x", "v"),
        np.array([[2, 3, 5], [1, 0, -1], [0, -1, 0]]),
    ]
    monkeypatch.setattr(open_modelica_runner, "ModelicaSystemOMC", lambda: model)
    library_file = tmp_path / "Plant.mo"
    libraries = (library_file, ("Modelica", "4.0.0"))
    runner = OpenModelicaRunner(Path("model.mo"), "Example", libraries=libraries)

    result = runner.run(start_time=2, stop_time=5)

    model.model.assert_called_once_with(
        model_name="Example",
        model_file=Path("model.mo"),
        libraries=[library_file.resolve().as_posix(), ("Modelica", "4.0.0")],
    )
    model.setSimulationOptions.assert_called_once_with(startTime=2, stopTime=5)
    model.simulate.assert_called_once_with()
    model.getSolutions.assert_any_call()
    model.getSolutions.assert_any_call(["time", "x", "v"])
    assert isinstance(result, Result)
    np.testing.assert_array_equal(result.time, [2, 3, 5])
    np.testing.assert_array_equal(result["x"], [1, 0, -1])
    np.testing.assert_array_equal(result["v"], [0, -1, 0])
