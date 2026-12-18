import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List
from zipfile import ZIP_DEFLATED, ZipFile

import casadi as ca
import fmpy
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt


class System(ABC):
    """Define a dynamic system that can be simulated with CasADi."""

    def __init__(self) -> None:
        """Initialize the system variables."""

        self.states: List[ca.MX] = []
        self.parameters: List[ca.MX] = []
        self.inputs: List[ca.MX] = []

    def add_state(self, name: str) -> ca.MX:
        """Create and register an individual state variable."""

        state = ca.MX.sym(name)
        self.states.append(state)
        return state

    def add_parameter(self, name: str) -> ca.MX:
        """Create and register an individual model parameter."""

        parameter = ca.MX.sym(name)
        self.parameters.append(parameter)
        return parameter

    def add_input(self, name: str) -> ca.MX:
        """Create and register an individual model input."""

        input_var = ca.MX.sym(name)
        self.inputs.append(input_var)
        return input_var

    @property
    def state_size(self) -> int:
        """Return the number of state variables."""

        return len(self.states)

    @property
    def state_names(self) -> List[str]:
        """Return the names of the states."""

        return [str(state) for state in self.states]

    @property
    def parameter_size(self) -> int:
        """Return the number of fixed model parameters."""

        return len(self.parameters)

    @property
    def parameter_names(self) -> List[str]:
        """Return the names of fixed model parameters."""

        return [str(parameter) for parameter in self.parameters]

    @property
    def input_size(self) -> int:
        """Return the number of time-varying model inputs."""

        return len(self.inputs)

    @property
    def input_names(self) -> List[str]:
        """Return the names of time-varying model inputs."""

        return [str(input_var) for input_var in self.inputs]

    @abstractmethod
    def state_derivatives(
        self,
        states: ca.MX,
        parameters: ca.MX,
        inputs: ca.MX,
    ) -> ca.MX:
        """Return the state derivatives."""

    def build_dae(self) -> ca.DaeBuilder:
        """Build the differential-algebraic equation model."""

        dae = ca.DaeBuilder(self.__class__.__name__)

        # Independent variable
        dae.add("t", "independent")

        # Add individual states and collect DAE variables
        states = [
            dae.add(
                str(state),
                "output",
                {"start": 0.0, "initial": "exact"},
            )
            for state in self.states
        ]

        # Add individual parameters
        parameters = [
            dae.add(str(parameter), "parameter", "tunable")
            for parameter in self.parameters
        ]

        # Add individual inputs
        inputs = [dae.add(str(input_var), "input") for input_var in self.inputs]

        # Combine individual DAE variables into vectors
        states = ca.vertcat(*states)
        parameters = ca.vertcat(*parameters)
        inputs = ca.vertcat(*inputs)

        # Setup equations
        derivatives = self.state_derivatives(
            states,
            parameters,
            inputs,
        )

        dae.eq(dae.der(states), derivatives, {})

        return dae

    def simulate(
        self,
        t_grid: npt.NDArray[np.float64],
        initial_conditions: npt.NDArray[np.float64],
        parameter_values: npt.NDArray[np.float64],
        input_values: npt.NDArray[np.float64],
    ) -> dict[str, ca.DM]:
        """Simulate with fixed parameters and one input sample per time point."""

        # Verify time grid
        if t_grid.ndim != 1 or t_grid.size < 2:
            raise ValueError("Time grid must contain at least two points.")

        if not np.all(np.diff(t_grid) > 0):
            raise ValueError("Time grid must be strictly increasing.")

        # Verify initial conditions
        if initial_conditions.shape != (self.state_size,):
            raise ValueError(
                f"Expected {self.state_size} initial conditions, "
                f"received shape {initial_conditions.shape}."
            )

        # Verify parameters
        if parameter_values.shape != (self.parameter_size,):
            raise ValueError(
                f"Expected {self.parameter_size} parameter values, "
                f"received shape {parameter_values.shape}."
            )

        # Verify inputs: one sample per time point
        if input_values.shape != (self.input_size, t_grid.size):
            raise ValueError(
                f"Expected input shape ({self.input_size}, {t_grid.size}), "
                f"received shape {input_values.shape}."
            )

        # Build DAE
        dae = self.build_dae()

        # Set initial conditions individually
        for name, value in zip(self.state_names, initial_conditions):
            dae.set_start(name, float(value))

        # Run simulation
        sim = ca.integrator(
            "sim",
            "cvodes",
            dae.create(),
            t_grid[0],
            t_grid,
        )

        # Combine initial conditions for integrator
        x0 = ca.vertcat(*[dae.start(name) for name in self.state_names])

        return sim(
            x0=x0,
            p=parameter_values,
            u=input_values,
        )

    def export_fmu(
        self,
        output_dir: str | Path = "dist",
        filename: str | None = None,
        include_dirs: list[str] | None = None,
    ) -> Path:
        """Export, compile, and package the model as an FMU."""

        # Create output directory
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Define FMU filename
        if filename is None:
            filename = f"{self.__class__.__name__}.fmu"

        if not filename.endswith(".fmu"):
            filename += ".fmu"

        output_path = output_dir / filename

        # Build DAE
        dae = self.build_dae()

        # Export model source files
        files = dae.export_fmu(
            {
                "no_warning": False,
            }
        )

        # Compile generated C sources
        compiler_options = {
            "include_dirs": [
                str((Path(fmpy.__file__).parent / "c-code").resolve()),
                *[str(Path(path).resolve()) for path in include_dirs or []],
            ],
        }

        if shutil.which("clang") is None:
            raise RuntimeError("Clang is required to export FMUs.")

        compiler_options.update(
            {
                "compiler": "clang",
                "compiler_setup": "",
                "compiler_flags": ["-c"],
                "compiler_include_flag": "-I",
                "compiler_output_flag": "-o ",
                "linker": "clang",
                "linker_setup": "",
                "linker_flags": ["-shared"],
                "linker_output_flag": "-o ",
            }
        )

        files = dae.compile_fmu(
            files,
            {"compiler_options": compiler_options},
        )

        # Package compiled files into an FMU. Python's ZIP writer avoids the
        # zero-byte archive entries produced by CasADi's packer on Windows.
        with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as archive:
            for local_name, archive_name in files.items():
                archive.write(
                    local_name,
                    archive_name.lstrip("./").replace("\\", "/"),
                )

        for local_name in files:
            Path(local_name).unlink(missing_ok=True)

        return output_path


class MassSpringDamper(System):
    """Represent a linear mass-spring-damper system."""

    def __init__(self) -> None:
        """Initialize states, parameters, and inputs."""

        super().__init__()

        # States
        self.position = self.add_state("position")
        self.velocity = self.add_state("velocity")

        # Parameters
        self.mass = self.add_parameter("mass")
        self.k = self.add_parameter("k")
        self.c = self.add_parameter("c")

        # Inputs
        self.force = self.add_input("force")

    def state_derivatives(
        self,
        states: ca.MX,
        parameters: ca.MX,
        inputs: ca.MX,
    ) -> ca.MX:
        """Calculate position and velocity derivatives."""

        position, velocity = ca.vertsplit(states)
        mass, k, c = ca.vertsplit(parameters)
        (force,) = ca.vertsplit(inputs)

        return ca.vertcat(
            velocity,
            (force - k * position - c * velocity) / mass,
        )


def main():
    """Simulate and plot the mass-spring-damper example."""

    # Variables
    mass = np.float64(1.0)
    k = np.float64(1.0)
    c = np.float64(0.1)

    initial_position = np.float64(1.0)
    initial_velocity = np.float64(0.0)

    t0 = 0.0
    tf = 50.0
    t = np.linspace(t0, tf, 1000)

    # Configure model
    mass_spring_damper = MassSpringDamper()

    # Initial conditions
    initial_conditions = np.array(
        [initial_position, initial_velocity],
        dtype=np.float64,
    )

    # Parameters
    parameter_values = np.array(
        [mass, k, c],
        dtype=np.float64,
    )

    # Inputs: one sample per time point
    input_values = np.zeros(
        (mass_spring_damper.input_size, t.size),
        dtype=np.float64,
    )

    # Display variable information
    print("States:", mass_spring_damper.state_names)
    print("Parameters:", mass_spring_damper.parameter_names)
    print("Inputs:", mass_spring_damper.input_names)

    # Display DAE
    dae = mass_spring_damper.build_dae()
    dae.disp()

    # Export as FMU and simulate it with FMPy
    fmu_path = mass_spring_damper.export_fmu()
    fmu_inputs = np.zeros(
        t.size,
        dtype=[
            ("time", np.float64),
            *[(name, np.float64) for name in mass_spring_damper.input_names],
        ],
    )
    fmu_inputs["time"] = t
    for index, name in enumerate(mass_spring_damper.input_names):
        fmu_inputs[name] = input_values[index]

    fmu_result = fmpy.simulate_fmu(
        str(fmu_path),
        start_time=float(t[0]),
        stop_time=float(t[-1]),
        input=fmu_inputs,
        start_values={
            **dict(zip(mass_spring_damper.state_names, initial_conditions)),
            **dict(zip(mass_spring_damper.parameter_names, parameter_values)),
        },
        output=mass_spring_damper.state_names,
    )

    # Plot
    plt.figure()
    plt.plot(fmu_result["time"], fmu_result["position"], label="Position")
    plt.plot(fmu_result["time"], fmu_result["velocity"], label="Velocity")
    plt.xlabel("Time")
    plt.ylabel("State")
    plt.grid(True)
    plt.legend()
    plt.show()


if __name__ == "__main__":
    main()
