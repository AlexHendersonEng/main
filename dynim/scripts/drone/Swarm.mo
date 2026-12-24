model Swarm
  // Variables
  parameter Real mass = 1.0;
  parameter Real external_force[3] = {0, 0, -9.81}; 
  parameter Real initial_velocity[3] = {1, 0, 0}; 
  parameter Real desired_speed[3] = {10.0, 0.0, 0.0};
  parameter Integer N = 10;
  parameter Integer random_seed = 12345
    "Seed used to generate the initial point-mass positions";
  parameter Real position_range = 10.0
    "Absolute range of each initial position component";

protected
  parameter Integer random_id =
    Modelica.Math.Random.Utilities.initializeImpureRandom(random_seed);
  parameter Real initial_positions[N, 3] = {
    {
      position_range * (2 * Modelica.Math.Random.Utilities.impureRandom(random_id) - 1)
      for j in 1:3
    }
    for i in 1:N
  };

public
  // Create drones with internally connected point masses and controllers.
  Drone drone[N](
    each mass = mass,
    each external_force = external_force,
    initial_position = initial_positions,
    each initial_velocity = initial_velocity,
    each desired_speed = desired_speed
  );
end Swarm;
