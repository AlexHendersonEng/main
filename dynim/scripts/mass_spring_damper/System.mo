model System
  // Desired displacement (setpoint)
  parameter Real reference = 1;

  // Mass-spring-damper system
  MassSpringDamper plant(
    m=1,
    k=1,
    c=1);

  // PID controller
  PIDController controller(
    Kp=5,
    Ki=1,
    Kd=0);

equation

  // Calculate the error and pass it to the PID controller
  controller.e = reference - plant.x;

  // Connect PID output to external force input
  connect(controller.u, plant.force);

end System;
