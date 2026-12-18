from abc import ABC, abstractmethod
import casadi as ca
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt
from typing import List


class System(ABC):
    """Define a dynamic system that can be simulated with CasADi."""

    @property
    @abstractmethod
    def state_size(self) -> int:
        """Return the number of state variables."""

    @property
    @abstractmethod
    def state_names(self) -> List[str]:
        """Return the names of the states"""

    @property
    @abstractmethod
    def parameter_size(self) -> int:
        """Return the number of fixed model parameters."""

    @property
    @abstractmethod
    def parameter_names(self) -> List[str]:
        """Return the names of fixed model parameters."""

    @property
    @abstractmethod
    def input_size(self) -> int:
        """Return the number of time-varying model inputs."""

    @property
    @abstractmethod
    def input_names(self) -> List[str]:
        """Return the names of time-varying model inputs."""

    @abstractmethod
    def state_derivatives(
        self, states: ca.MX, parameters: ca.MX, inputs: ca.MX
    ) -> ca.MX:
        """Return the state derivatives for the supplied states, parameters, and inputs."""

    def build_dae(self) -> ca.DaeBuilder:
        """Build DAE"""
        # Crete DAE
        dae = ca.DaeBuilder(self.__class__.__name__)

        # Setup variables
        dae.add("t", "independent")
        states = dae.add(
            "x",
            "output",
            {"dimension": [self.state_size]},
        )
        parameters = dae.add(
            "p",
            "parameter",
            "tunable",
            {"dimension": [self.parameter_size]},
        )
        inputs = dae.add(
            "u",
            "input",
            {"dimension": [self.input_size]},
        )

        # Setup equations
        state_derivatives = self.state_derivatives(states, parameters, inputs)
        dae.eq(dae.der(states), state_derivatives, {})

        return dae

    def simulate(
        self,
        t_grid: npt.NDArray[np.float64],
        initial_conditions: npt.NDArray[np.float64],
        parameter_values: npt.NDArray[np.float64],
        input_values: npt.NDArray[np.float64],
    ) -> dict[str, ca.DM]:
        """Simulate with fixed parameters and one input sample per time interval."""
        # Verify inputs
        if initial_conditions.shape != (self.state_size,):
            raise ValueError(
                f"Expected {self.state_size} initial conditions, "
                f"received shape {initial_conditions.shape}"
            )

        if parameter_values.shape != (self.parameter_size,):
            raise ValueError(
                f"Expected {self.parameter_size} parameter values, "
                f"received shape {parameter_values.shape}."
            )

        if input_values.shape != (self.input_size, t_grid.size - 1):
            raise ValueError(
                f"Expected input shape ({self.input_size}, {t_grid.size - 1}), "
                f"received shape {input_values.shape}."
            )

        # Build DAE
        dae = self.build_dae()

        # Set initial conditions
        dae.set_start("x", initial_conditions)

        # Run simulation
        sim = ca.integrator("sim", "cvodes", dae.create(), t_grid[0], t_grid)
        integrator_inputs = np.concatenate(
            (input_values[:, :1], input_values),
            axis=1,
        )

        return sim(
            x0=dae.start(dae.x()),
            p=parameter_values,
            u=integrator_inputs,
        )

    def export_fmu(self) -> None:
        """Export model as an FMU"""
        # Build DAE
        dae = self.build_dae()

        # Export FMU
        dae.export_fmu()


class MassSpringDamper(System):
    """Represent a linear mass-spring-damper system."""

    @property
    def state_size(self) -> int:
        """Return the position and velocity state count."""

        return 2

    @property
    def state_names(self) -> List[str]:
        """Return the names of the states"""
        return ["position", "velocity"]

    @property
    def parameter_size(self) -> int:
        """Return the mass, stiffness, and damping parameter count."""

        return 3

    @property
    def parameter_names(self) -> List[str]:
        """Return the names of fixed model parameters."""
        return ["mass", "k", "c"]

    @property
    def input_size(self) -> int:
        """Return the external force input count."""

        return 1

    @property
    def input_names(self) -> List[str]:
        """Return the names of time-varying model inputs."""
        return ["force"]

    def state_derivatives(
        self, states: ca.MX, parameters: ca.MX, inputs: ca.MX
    ) -> ca.MX:
        """Calculate position and velocity derivatives from the DAE variables."""

        return ca.vertcat(
            states[1],
            (inputs[0] - parameters[1] * states[0] - parameters[2] * states[1])
            / parameters[0],
        )


def main():
    """Simulate and plot the mass-spring-damper example."""

    # Variables
    mass = np.float64(1.0)
    k = np.float64(1.0)
    c = np.float64(0.1)
    initial_position = np.float64(1.0)
    initial_velocity = np.float64(1.0)
    t0 = 0
    tf = 50
    t = np.linspace(t0, tf, 1000)

    # Configure the model and its DAE values
    mass_spring_damper = MassSpringDamper()
    initial_conditions = np.array([initial_position, initial_velocity])
    parameters = np.array([mass, k, c], dtype=np.float64)
    force = np.zeros((mass_spring_damper.input_size, t.size - 1), dtype=np.float64)

    # Display
    dae = mass_spring_damper.build_dae()
    dae.disp()

    # Export as FMU
    # mass_spring_damper.export_fmu()

    # Solve
    res = mass_spring_damper.simulate(t, initial_conditions, parameters, force)
    pos = np.array(res["xf"][0, :]).ravel()
    vel = np.array(res["xf"][1, :]).ravel()

    # Plot
    plt.figure()
    plt.plot(t, pos)
    plt.plot(t, vel)
    plt.xlabel("t")
    plt.ylabel("x")
    plt.grid(True)
    plt.show()


if __name__ == "__main__":
    main()
