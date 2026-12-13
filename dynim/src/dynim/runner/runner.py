from abc import ABC, abstractmethod

from dynim.result import Result


class Runner(ABC):
    """Define the interface for Modelica simulation runners."""

    @abstractmethod
    def run(self, start_time: float = 0, stop_time: float = 10) -> Result:
        """Run a simulation and return its results."""
        ...
