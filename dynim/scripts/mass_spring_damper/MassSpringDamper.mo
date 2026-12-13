block MassSpringDamper
  // Mass spring damper parameters
  parameter Real m = 1 "Mass";
  parameter Real k = 1 "Spring constant";
  parameter Real c = 1 "Damping coefficient";

  // Inputs
  Modelica.Blocks.Interfaces.RealInput force "External force applied to the mass";

  // Outputs
  Modelica.Blocks.Interfaces.RealOutput x(
    start=0,
    fixed=true) "Displacement of the mass";
  Modelica.Blocks.Interfaces.RealOutput v(
    start=0,
    fixed=true) "Velocity of the mass";
equation
  m * der(v) = - c * v - k * x + force;
  der(x) = v;
end MassSpringDamper;
