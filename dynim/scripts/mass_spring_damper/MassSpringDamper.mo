model MassSpringDamper
  parameter Real m = 1 "Mass";
  parameter Real k = 100 "Spring constant";
  parameter Real c = 0.5 "Damping coefficient";
  Real x(start = 1) "Displacement";
  Real v(start = 0) "Velocity";
equation
  m * der(v) + c * v + k * x = 0;
  der(x) = v;
end MassSpringDamper;
