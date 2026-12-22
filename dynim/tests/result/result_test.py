from unittest.mock import MagicMock

import numpy as np
import pytest

from dynim.result import Result
from dynim.result import result as result_module


def test_result_stores_time_and_variable_arrays():
    """Store result data as one-dimensional NumPy arrays."""
    result = Result(
        np.array([[0, 1, 2]]),
        {"x": np.array([[3, 4, 5]])},
    )

    np.testing.assert_array_equal(result.time, [0, 1, 2])
    np.testing.assert_array_equal(result["x"], [3, 4, 5])
    assert isinstance(result.time, np.ndarray)
    assert isinstance(result.variables["x"], np.ndarray)


def test_result_rejects_variables_with_mismatched_lengths():
    """Reject result variables that do not match the time vector."""
    with pytest.raises(ValueError, match="expected 2 time points"):
        Result(np.array([0, 1]), {"x": np.array([3])})


def test_result_lists_available_variables():
    """Return available variable names in their insertion order."""
    result = Result(
        np.array([0, 1]),
        {"x": np.array([3, 4]), "v": np.array([5, 6])},
    )

    assert result.list_variables() == ["x", "v"]


def test_plot_uses_supplied_axes_without_showing(monkeypatch):
    """Plot selected variables on caller-provided axes without showing."""
    result = Result(
        np.array([0, 1]),
        {"x": np.array([3, 4]), "v": np.array([5, 6])},
    )
    axes = MagicMock()
    show = MagicMock()
    subplots = MagicMock()
    monkeypatch.setattr(result_module.plt, "show", show)
    monkeypatch.setattr(result_module.plt, "subplots", subplots)

    result.plot("x", "v", ax=axes)

    assert [call.kwargs["label"] for call in axes.plot.call_args_list] == ["x", "v"]
    show.assert_not_called()
    subplots.assert_not_called()


def test_plot_creates_axes_when_none_are_supplied(monkeypatch):
    """Create axes when plotting without a supplied axes object."""
    result = Result(np.array([0, 1]), {"x": np.array([3, 4])})
    axes = MagicMock()
    subplots = MagicMock(return_value=(MagicMock(), axes))
    monkeypatch.setattr(result_module.plt, "subplots", subplots)

    result.plot("x")

    subplots.assert_called_once_with()
    axes.plot.assert_called_once_with(result.time, result["x"], label="x")
