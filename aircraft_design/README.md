# Aircraft Design

## OpenVSP Configuration

```PowerShell
# Set the OpenVSP installation directory
$env:OPENVSP_ROOT = "C:\path\to\OpenVSP-3.55.0-win64-Python3.13\OpenVSP-3.55.0-win64"

# Create a directory junction in the project root
New-Item -ItemType Junction -Path OpenVSP -Target $env:OPENVSP_ROOT

# Install project dependencies
uv sync
```

```bash
# Set the OpenVSP installation directory
export OPENVSP_ROOT="/path/to/OpenVSP"

# Create a symbolic link in the project root
ln -s "$OPENVSP_ROOT" OpenVSP

# Install project dependencies
uv sync
```

## AeroSandbox Aircraft

`aerosandbox_demo.py` builds a general-aviation aircraft, runs an AeroBuildup aerodynamic study, solves trim,
and integrates full six-degree-of-freedom control-pulse trajectories.

```PowerShell
# Generate the geometry, aerodynamic study, control-surface and trajectory plots.
.venv\Scripts\python.exe aerosandbox_demo.py
```

## Panda3D Flight Simulator

`panda3d_demo.py` lets you fly the same aircraft interactively in a synthetic Panda3D environment. The flight model
uses the AeroBuildup data from `aerosandbox_demo.py`, so the handling matches the offline analysis.

```PowerShell
# Open the interactive simulator.
.venv\Scripts\python.exe panda3d_demo.py

# Render offscreen screenshots to the ignored output directory instead of opening a window.
.venv\Scripts\python.exe panda3d_demo.py --smoke-test
```

### Controls

| Keys | Action |
| --- | --- |
| W / S or Up / Down | Pitch up / down |
| A / D or Left / Right | Roll left / right |
| Q / E | Yaw left / right |
| R / F | Increase / decrease throttle |
| C | Cycle chase, cockpit and wing cameras |
| P | Pause or resume the simulation |
| X | Reset to the trimmed cruise start |
| H | Toggle the help overlay |
| Esc | Quit |

The status readouts show airspeed, altitude, vertical speed, heading, throttle, angle of attack and bank angle.
