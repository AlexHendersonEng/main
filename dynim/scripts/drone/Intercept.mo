model Intercept
  // Variables
  parameter Real mass = 1.0;
  parameter Real external_force[3] = {0, 0, -9.81}; 
  parameter Real initial_velocity[3] = {1, 0, 0}; 
  parameter Real initial_position[3] = {0, 0, 0};
  parameter Real target_position[3] = {10.0, 10.0, 10.0};

  output Real interceptor_position[3];
  output Real interceptor_velocity[3];

protected
  PointMass point_mass(
    mass = mass,
    external_force = external_force,
    initial_position = initial_position,
    initial_velocity = initial_velocity
  );
  PositionController position_controller;

equation
  connect(point_mass.position, position_controller.position);
  position_controller.desired_position = target_position;
  connect(position_controller.force, point_mass.force);
  // Expose protected point-mass states for simulation result consumers.
  interceptor_position = point_mass.position;
  interceptor_velocity = point_mass.velocity;

end Intercept;
