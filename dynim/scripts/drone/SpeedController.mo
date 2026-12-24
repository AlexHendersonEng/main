block SpeedController
  // Inputs
  Modelica.Blocks.Interfaces.RealInput velocity[3];
  Modelica.Blocks.Interfaces.RealInput desired_speed[3];

  // Outputs
  Modelica.Blocks.Interfaces.RealOutput force[3];

protected
  Modelica.Blocks.Continuous.PID controller[3](
    each k=2.0,
    each Ti=1.0,
    each Td=0.0
  );

equation
  // Compute the control error
  for i in 1:3 loop
    controller[i].u = desired_speed[i] - velocity[i];
    force[i] = controller[i].y;
  end for;
end SpeedController;
