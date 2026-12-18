import numpy as np
import numpy.typing as npt
import matplotlib.pyplot as plt
from typing import List


EPSILON = np.float32(1e-6)


class PIDController:
    def __init__(self, kp: np.float64, ki: np.float64, kd: np.float64):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.integral_error = None
        self.previous_error = None

    def output(self, error: npt.NDArray[np.float64], dt: np.float64):
        if self.integral_error is None:
            self.integral_error = np.zeros_like(error)

        if self.previous_error is None:
            self.previous_error = np.zeros_like(error)

        derivative_error = (error - self.previous_error) / dt
        self.integral_error += error * dt
        return (
            self.kp * error + self.ki * self.integral_error + self.kd * derivative_error
        )


class Step:
    def __init__(
        self,
        init_val: npt.NDArray[np.float64],
        step_val: npt.NDArray[np.float64],
        step_time: np.float64,
    ):
        self.init_val = init_val
        self.step_val = step_val
        self.step_time = step_time

    def output(self, t: np.float64):
        if t < self.step_time:
            return self.init_val

        return self.step_val


class Agent:
    def __init__(
        self,
        mass: np.float64,
        pos: npt.NDArray[np.float64],
        vel: npt.NDArray[np.float64],
    ):
        self.mass = mass
        self.pos = pos
        self.vel = vel
        self.acc = np.array([0, 0, 0])

    def input(self, acc: npt.NDArray[np.float64]):
        self.acc = acc

    def update(self, dt: np.float64):
        self.vel += self.acc * dt
        self.pos += self.vel * dt + 0.5 * self.acc * dt**2


def swarm_centre(agents: List[Agent]) -> npt.NDArray[np.float64]:
    centre = np.zeros(3)
    for i in range(len(agents)):
        centre += agents[i].pos

    return centre / len(agents)


def swarm_velocity(agents: List[Agent]) -> npt.NDArray[np.float64]:
    vel = np.zeros(3)
    for i in range(len(agents)):
        vel += agents[i].vel

    return vel / len(agents)


def main():
    # Variables
    mass = np.float64(1.0)
    n_agents = 5
    t0 = np.float64(0)
    tf = np.float64(50)
    dt = np.float64(0.1)
    k_cohesion = 0.01
    k_alignment = 0.1
    k_separation = 0.02

    # Create shtuff
    agents = []
    for _ in range(n_agents):
        pos = np.array(
            [
                0,
                np.random.uniform(low=-10.0, high=10.0),
                np.random.uniform(low=-10.0, high=10.0),
            ],
            dtype=np.float64,
        )
        vel = np.array(
            [
                1.0,
                np.random.uniform(low=-1.0, high=1.0),
                np.random.uniform(low=-1.0, high=1.0),
            ],
            dtype=np.float64,
        )
        agents.append(Agent(mass, pos, vel))

    # Configure output
    output = {
        "t": np.array(t0.copy()),
        "agents": [],
    }

    for i in range(n_agents):
        output["agents"].append(
            {
                "pos": agents[i].pos,
                "vel": agents[i].vel,
            }
        )

    # Solve loop
    t = t0
    while t < tf:
        # Dynamics
        centre = swarm_centre(agents)
        vel = swarm_velocity(agents)

        for i in range(n_agents):
            # Cohesion
            acc_command = k_cohesion * (centre - agents[i].pos)

            # Alignment
            acc_command += k_alignment * (vel - agents[i].vel)

            # Separation
            sep_acc_command = 0
            for j in range(n_agents):
                if i == j:
                    continue

                sep_acc_command -= (agents[j].pos - agents[i].pos) / np.linalg.norm(
                    agents[j].pos - agents[i].pos
                )

            sep_acc_command /= n_agents - 1
            acc_command += k_separation * sep_acc_command

            # Update agent
            agents[i].input(acc_command)
            agents[i].update(dt)

        # Time update
        t += dt

        # Log
        output["t"] = np.append(output["t"], t.copy())
        for i in range(n_agents):
            output["agents"][i]["pos"] = np.vstack(
                (output["agents"][i]["pos"], agents[i].pos)
            )
            output["agents"][i]["vel"] = np.vstack(
                (output["agents"][i]["vel"], agents[i].vel)
            )

    # Plot trajectory
    fig = plt.figure()
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    for i in range(n_agents):
        ax.plot(
            output["agents"][i]["pos"][:, 0],
            output["agents"][i]["pos"][:, 1],
            output["agents"][i]["pos"][:, 2],
            label=f"Trajectory {i}",
        )
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z")
    ax.grid(True)
    ax.legend()

    # # Plot velocity
    # fig1 = plt.figure()
    #
    # # Plot x velocity
    # ax1 = fig1.add_subplot(3, 1, 1)
    # ax1.plot(output["t"], output["agent"]["vel"][:, 0], label="X Velocity")
    # ax1.plot(output["t"], output["step"][:, 0], linestyle=":",  color="k", label="Command")
    # ax1.grid(True)
    # ax1.legend()
    #
    # # Plot y velocity
    # ax2 = fig1.add_subplot(3, 1, 2)
    # ax2.plot(output["t"], output["agent"]["vel"][:, 1])
    # ax2.plot(output["t"], output["step"][:, 1], linestyle=":", color="k", label="Command")
    # ax2.grid(True)
    # ax2.legend()
    #
    #
    # # Plot z velocity
    # ax3 = fig1.add_subplot(3, 1, 3)
    # ax3.plot(output["t"], output["agent"]["vel"][:, 2])
    # ax3.plot(output["t"], output["step"][:, 2], linestyle=":", color="k", label="Command")
    # ax3.grid(True)
    # ax3.set_xlabel("Time")
    # ax3.legend()

    plt.show()


if __name__ == "__main__":
    main()
