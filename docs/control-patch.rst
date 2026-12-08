Proposed RoboChart Control patch
================================

The ``Control`` controller declares sensor and movement interfaces, but
its state machine in ``Control.rct`` only enters the idle state. The proposed
patch completes the path from the simulated sensor through Adaptation
and back to the simulated movement interface.

1. In the idle state, receive ``Sensors.lidar`` as ``Seq(real)``. Put the
   sequence in a ``LaserScan`` record with the sensor's configured angular
   increment in radians. Emit ``laserScan : LaserScan`` on the existing
   connection to Adaptation.
2. Receive ``spinConfig : SpinConfig`` from Adaptation. Execute its
   ``Direction`` commands in order through ``Movement.move``, with zero
   linear velocity and the command's angular velocity for its duration.
   Stop rotation at the end of the sequence and define how the plan's
   ``period`` controls repetition before implementing it.
3. Keep accepting lidar scans while a plan is running. Define what
   happens when a new plan arrives during a spin, and how the simulator
   confirms that it applied or completed the plan.

Keep the existing ``Turtlebot.rct`` connections. Generate platform
bindings for the sensor and movement ports, and have the simulator
implement the same native rpclpy contract. The acceptance test should
regenerate the code, start the services with the bridge stopped, and
observe a scan pass through Control into Adaptation. It should then
verify that Control receives the resulting spin plan, that the simulator
executes all of its commands, and that a later scan reflects the movement.
