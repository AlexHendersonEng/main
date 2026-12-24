from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from dynim.runner import OpenModelicaRunner


def main() -> None:
    """Run the interception simulation and plot the interceptor and target."""

    # Intercept.mo contains one point mass, unlike the multi-drone swarm model.
    current_dir = Path(__file__).parent
    model_file = current_dir / "Intercept.mo"
    model_name = model_file.stem
    libraries = (
        model_file.with_name("PointMass.mo"),
        model_file.with_name("PositionController.mo"),
    )

    runner = OpenModelicaRunner(model_file, model_name, libraries=libraries)
    result = runner.run(start_time=0, stop_time=10)

    print("Available variables:", result.list_variables())

    # Read the target parameter from the simulation instead of duplicating it.
    target_position = np.array(
        [result[f"target_position[{component}]"][0] for component in range(1, 4)]
    )
    fig = plt.figure()
    ax_traj = fig.add_subplot(1, 1, 1, projection="3d")
    ax_traj.plot(
        result["interceptor_position[1]"],
        result["interceptor_position[2]"],
        result["interceptor_position[3]"],
        label="Interceptor",
    )
    ax_traj.scatter(
        *target_position,
        color="tab:red",
        marker="x",
        s=80,
        label="Target",
    )
    ax_traj.set_xlabel("X Position [m]")
    ax_traj.set_ylabel("Y Position [m]")
    ax_traj.set_zlabel("Z Position [m]")
    ax_traj.set_title("Interceptor and Target Trajectory")
    ax_traj.grid(True)
    ax_traj.legend()

    fig_vel = plt.figure()
    ax_vel = fig_vel.add_subplot(1, 1, 1)
    for component, label in enumerate(("Vx", "Vy", "Vz"), start=1):
        ax_vel.plot(
            result[f"interceptor_velocity[{component}]"],
            label=label,
        )
    ax_vel.set_xlabel("Time [s]")
    ax_vel.set_ylabel("Velocity [m/s]")
    ax_vel.set_title("Interceptor Velocity")
    ax_vel.grid(True)
    ax_vel.legend()

    plt.show()


if __name__ == "__main__":
    main()
