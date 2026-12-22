import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes


class Result:
    """Store simulation time series and provide plotting."""

    def __init__(self, time: np.ndarray, variables: dict[str, np.ndarray]) -> None:
        """Create a result from time and named simulation variables."""
        self.time = np.asarray(time).reshape(-1)
        self.variables = {
            name: np.asarray(values).reshape(-1) for name, values in variables.items()
        }

        for name, values in self.variables.items():
            if values.size != self.time.size:
                raise ValueError(
                    f"Variable {name!r} has {values.size} values; "
                    f"expected {self.time.size} time points."
                )

    def __getitem__(self, variable: str) -> np.ndarray:
        """Return one variable's values."""
        return self.variables[variable]

    def list_variables(self) -> list[str]:
        """Return the names of variables available in the result."""
        return list(self.variables)

    def plot(self, *variables: str, ax: Axes | None = None) -> None:
        """Plot requested simulation variables on the supplied or current axes."""

        if not variables:
            raise ValueError("Provide at least one variable to plot.")

        if ax is None:
            _, ax = plt.subplots()

        for variable in variables:
            ax.plot(self.time, self.variables[variable], label=variable)
