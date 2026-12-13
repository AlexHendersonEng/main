block PIDController
  // Parameters
  parameter Real Kp = 1 "Proportional gain";
  parameter Real Ki = 0 "Integral gain";
  parameter Real Kd = 0 "Derivative gain";

  // Input
  Modelica.Blocks.Interfaces.RealInput e "Error signal";

  // Output
  Modelica.Blocks.Interfaces.RealOutput u "Control signal";

  // Internal variables
  Real integralError(start=0, fixed=true) "Integral of the error signal";
  Real derivativeError "Derivative of the error signal";
equation
  der(integralError) = e;
  derivativeError = der(e);
  u = Kp * e + Ki * integralError + Kd * derivativeError;
end PIDController;
