from pathlib import Path

from dynim.runner import ModelicaRunner, OpenModelicaRunner, RumocaRunner
import matplotlib.pyplot as plt


def main():
    """Run the mass-spring-damper example with all available implementations."""

    model_file = Path(__file__).parent / "MassSpringDamper.mo"

    for runner in (
        RumocaRunner(model_file, "MassSpringDamper"),
        ModelicaRunner(model_file, "MassSpringDamper"),
        OpenModelicaRunner(model_file, "MassSpringDamper"),
    ):
        result = runner.run(start_time=0, stop_time=10)
        result.plot("x", "v")
        plt.xlabel("Time [s]")
        plt.ylabel("Displacement [m] / Velocity [m/s]")
        plt.grid(True)
        plt.legend()
        plt.show()


if __name__ == "__main__":
    main()
