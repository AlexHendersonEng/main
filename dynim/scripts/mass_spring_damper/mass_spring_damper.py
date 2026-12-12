from pathlib import Path

import matplotlib.pyplot as plt
import modelica
import rumoca as rm
from OMPython import ModelicaSystemOMC


def run_with_rumoca():
    """Run the mass-spring-damper model with Rumoca."""

    session = rm.Session()
    m = session.load(
        Path(__file__).parent / "MassSpringDamper.mo", model="MassSpringDamper"
    )
    r = m.simulate(t=(0, 10))
    r.plot("x", "v")
    plt.grid(True)
    plt.xlabel("Time (s)")
    plt.ylabel("Displacement (m) / Velocity (m/s)")
    plt.show()


def run_with_modelica():
    """Run the mass-spring-damper model with the Modelica package."""

    result = modelica.run(
        Path(__file__).parent / "MassSpringDamper.mo",
        model="MassSpringDamper",
        stop=10,
    )
    plt.figure()
    plt.plot(result.time, result["x"], label="Displacement (m)")
    plt.plot(result.time, result["v"], label="Velocity (m/s)")
    plt.xlabel("Time (s)")
    plt.ylabel("Displacement (m) / Velocity (m/s)")
    plt.legend()
    plt.grid(True)
    plt.show()


def run_with_openmodelica():
    """Run the mass-spring-damper model with OpenModelica."""

    model = ModelicaSystemOMC()
    model.model(
        model_name="MassSpringDamper",
        model_file=Path(__file__).parent / "MassSpringDamper.mo",
    )
    model.setSimulationOptions(stopTime=10)
    model.simulate()
    time, displacement, velocity = model.getSolutions(["time", "x", "v"])

    plt.figure()
    plt.plot(time, displacement, label="Displacement (m)")
    plt.plot(time, velocity, label="Velocity (m/s)")
    plt.xlabel("Time (s)")
    plt.ylabel("Displacement (m) / Velocity (m/s)")
    plt.legend()
    plt.grid(True)
    plt.show()


def main():
    """Run the mass-spring-damper example with all available implementations."""

    run_with_rumoca()
    run_with_modelica()
    run_with_openmodelica()


if __name__ == "__main__":
    main()
