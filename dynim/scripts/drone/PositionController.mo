block PositionController
  // Inputs
  Modelica.Blocks.Interfaces.RealInput position[3];
  Modelica.Blocks.Interfaces.RealInput desired_position[3];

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
    controller[i].u = desired_position[i] - position[i];
    force[i] = controller[i].y;
  end for;
end PositionController;
