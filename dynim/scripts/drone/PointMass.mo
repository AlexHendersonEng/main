block PointMass
  // Parameters
  parameter Real mass = 1 "Mass";
  parameter Real initial_position[3] = {0, 0, 0}
    "Initial position vector";
  parameter Real initial_velocity[3] = {0, 0, 0}
    "Initial velocity vector";
  parameter Real external_force[3] = {0, 0, -9.81}
    "External force";
  
  // Inputs
  Modelica.Blocks.Interfaces.RealInput force[3]
    "Force input";

  // Outputs
  Modelica.Blocks.Interfaces.RealOutput position[3]
    "Position vector";
  Modelica.Blocks.Interfaces.RealOutput velocity[3]
    "Velocity vector";

initial equation
  position = initial_position;
  velocity = initial_velocity;

equation
  der(position) = velocity;
  der(velocity) = (external_force + force)/mass;

end PointMass;
