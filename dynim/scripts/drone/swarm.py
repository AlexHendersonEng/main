from pathlib import Path

import matplotlib.pyplot as plt

from dynim.runner import OpenModelicaRunner


def main():
    """Run the multi-drone simulation and plot each drone's point mass."""

    # Setup run
    current_dir = Path(__file__).parent
    model_file = current_dir / "Swarm.mo"
    model_name = model_file.stem
    libraries = (
        model_file.with_name("PointMass.mo"),
        model_file.with_name("SpeedController.mo"),
        model_file.with_name("Drone.mo"),
        model_file.with_name("PositionController.mo"),
    )

    # Run simulation
    runner = OpenModelicaRunner(model_file, model_name, libraries=libraries)
    result = runner.run(start_time=0, stop_time=10)
    drone_count = 10

    # Print available variables
    print("Available variables:", result.list_variables())

    # Plot trajectories for all point masses.
    fig = plt.figure()
    ax_traj = fig.add_subplot(1, 1, 1, projection="3d")
    for index in range(1, drone_count + 1):
        ax_traj.plot(
            result[f"drone[{index}].point_mass.position[1]"],
            result[f"drone[{index}].point_mass.position[2]"],
            result[f"drone[{index}].point_mass.position[3]"],
            label=f"Drone {index}",
        )
    ax_traj.set_xlabel("X Position [m]")
    ax_traj.set_ylabel("Y Position [m]")
    ax_traj.set_zlabel("Z Position [m]")
    ax_traj.set_title("Point Mass Trajectory")
    ax_traj.grid(True)
    ax_traj.legend()

    # Plot velocities
    fig_vel = plt.figure()
    ax_vel = fig_vel.add_subplot(1, 1, 1)
    for index in range(1, drone_count + 1):
        ax_vel.plot(
            result[f"drone[{index}].point_mass.velocity[1]"],
            label=f"Drone {index} Vx",
        )
        ax_vel.plot(
            result[f"drone[{index}].point_mass.velocity[2]"],
            label=f"Drone {index} Vy",
        )
        ax_vel.plot(
            result[f"drone[{index}].point_mass.velocity[3]"],
            label=f"Drone {index} Vz",
        )
    ax_vel.set_xlabel("Time [s]")
    ax_vel.set_ylabel("Velocity [m/s]")
    ax_vel.set_title("Point Mass Velocities")
    ax_vel.grid(True)
    ax_vel.legend()

    plt.show()


if __name__ == "__main__":
    main()
