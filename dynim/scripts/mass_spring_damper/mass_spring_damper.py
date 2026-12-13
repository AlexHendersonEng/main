from pathlib import Path

import matplotlib.pyplot as plt

from dynim.runner import OpenModelicaRunner


def main():
    """Run the mass-spring-damper example with all available implementations."""

    current_dir = Path(__file__).parent
    model_file = current_dir / "System.mo"
    model_name = model_file.stem
    libraries = (
        model_file.with_name("MassSpringDamper.mo"),
        model_file.with_name("PIDController.mo"),
    )

    runner = OpenModelicaRunner(model_file, model_name, libraries=libraries)
    result = runner.run(start_time=0, stop_time=20)
    result.plot("plant.x", "plant.v")
    plt.xlabel("Time [s]")
    plt.ylabel("Displacement [m] / Velocity [m/s]")
    plt.grid(True)
    plt.legend()
    plt.show()


if __name__ == "__main__":
    main()
