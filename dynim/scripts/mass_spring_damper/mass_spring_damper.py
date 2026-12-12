from pathlib import Path
import rumoca as rm
import matplotlib.pyplot as plt


def main():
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


if __name__ == "__main__":
    main()
