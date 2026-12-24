block Drone
  // Variables
  parameter Real mass = 1.0;
  parameter Real external_force[3] = {0, 0, -9.81}; 
  parameter Real initial_velocity[3] = {1, 0, 0}; 
  parameter Real initial_position[3] = {0, 0, 0};
  parameter Real desired_speed[3] = {10.0, 0.0, 0.0};

  // Create point masses
  PointMass point_mass(
    mass = mass,
    external_force = external_force,
    initial_position = initial_position,
    initial_velocity = initial_velocity
  );

  // Speed controllers
  SpeedController speed_controller;

equation
  speed_controller.desired_speed = desired_speed;
  connect(point_mass.velocity, speed_controller.velocity);
  connect(speed_controller.force, point_mass.force);

end Drone;
