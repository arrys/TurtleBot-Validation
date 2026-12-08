Control limitation in the upstream model
========================================

This project uses the upstream RoboChart models as read-only inputs.
The ``Control`` controller declares sensor and movement interfaces, but
its state machine in ``Control.rct`` only enters the idle state. Direct
validation through Control is blocked with the current model. The
Compose smoke test exercises Adaptation through the bridge.

The following describes behavior the upstream model would need to define
before a direct test could validate it.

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

The direct test would also require generated platform bindings for the
sensor and movement ports and a simulator that implements the same native
rpclpy contract. With the bridge stopped, the test would check that a scan
passes through Control to Adaptation, that Control receives the resulting
spin plan, and that the simulator executes the plan and produces a scan
that reflects the movement.
