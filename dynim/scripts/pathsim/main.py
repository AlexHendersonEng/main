from pathsim import Simulation, Connection
from pathsim.blocks import Integrator, Amplifier, Scope
import matplotlib.pyplot as plt

# Create blocks
integ = Integrator(1.0)  # Initial value x(0) = 1.0
amp = Amplifier(-0.5)  # Gain = -0.5
scope = Scope()  # Records the output

# Create connections
connections = [
    Connection(integ, amp, scope),  # integ -> amp, integ -> scope
    Connection(amp, integ),  # amp -> integ (feedback)
]

# Build and run simulation
sim = Simulation([integ, amp, scope], connections)
sim.run(10.0)

# Plot results
scope.plot()
plt.xlabel("Time [s]")
plt.ylabel("Output")
plt.grid(True)
plt.show()
