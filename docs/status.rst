Validation status
=================

Assessment as of 8 December 2026.

.. list-table::
   :header-rows: 1
   :widths: 23 19 58

   * - Step
     - Status
     - Evidence and limits
   * - Fetch the RoboChart models
     - Verified
     - The SSH checkout and subsequent pull succeeded. The private model
       checkout is ignored by Git.
   * - Convert RoboChart to AADL
     - Verified with a built-in import warning
     - RoboTransform exported the TurtleBot AADL bundle and reported
       that it could not find a standalone file for the built-in
       RoboChart package ``sequence_toolkit``. The lidar ports in
       ``Control.aadl`` and ``Turtlebot.aadl`` now use
       ``messages::RealSequence``. Reloading the AADL bundle preserves
       the sequence of real values.
   * - Generate Python from AADL
     - Verified
     - After the lidar type fix, both the exported AADL directory and
       JSON model produced Python that compiled. The simulator smoke
       test passed with the regenerated directory-based app and the
       bridge. The generated Python simulates the built-in sequence
       toolkit functions used by the navigation model.
   * - Send simulator lidar scans to the app
     - Verified
     - An occluded scan reached the generated Monitor through Redis.
       The bridge uses the Adaptation input because the generated
       Control state machine has no scan handler.
   * - Plan and apply an adaptation
     - Verified for global occlusion
     - The generated app detected the anomaly, planned a spin, accepted
       it, and sent it to the simulator. The simulator switched to spin
       mode and uses the first command as its waypoint sweep.
   * - Run the simulator stack
     - Verified with Docker Compose
     - Redis, the generated app, the bridge, and the dashboard started
       together. Turning on occlusion and random walk in the dashboard
       produced a spin plan that reached the simulator. The generated
       app is mounted read-only and can be regenerated separately.
   * - Run directly through Control
     - Blocked by the upstream model
     - The RoboChart inputs are read-only for this project, and the
       upstream Control state machine has no scan or spin handler. See
       :doc:`the Control limitation <control-patch>` for the behavior a
       direct test would require.
   * - Validate navigation more broadly
     - Pending
     - The smoke test covers one simulator scenario. Navigation across
       other occlusion patterns, real robot behavior, and correspondence
       with the original RoboChart semantics remain unverified.

CI checks the Compose configuration, builds the runtime image, and builds
the Sphinx docs. The simulator smoke test runs locally because the model
and simulator checkouts and the RoboTransform dependency need SSH access.

Validation with read-only RoboChart
-----------------------------------

* **RoboChart to AADL to Python — verified.** The upstream model can be
  regenerated through both stages. The AADL preserves the lidar sequence
  type, and the generated Python compiles and starts.
* **Simulator to Adaptation and back via the bridge — verified.** An
  occluded scan triggers a plan and the simulator enters spin mode.
  Control is outside this test path.
* **Simulator to Control over native rpclpy — pending.** Once the
  simulator and generated app expose matching native platform endpoints,
  a test can verify that the lidar input reaches Control and that no
  ``laserScan`` event follows. The test runs with the bridge stopped and
  sends the native payload unchanged. The upstream Control state machine
  has no handler to continue the scan-to-motion path.

Minor issues
------------

**Lidar scan interface mismatch.** RoboChart declares the typed event
``laserScan : LaserScan`` in ``Control.rct``. The wrapper module in
``Turtlebot.rct`` connects that event from Control to Adaptation.
RoboTransform uses the model's event name on the generated rpclpy topic,
which carries a knowledge reference. The simulator publishes raw JSON on
``/Scan``. The bridge handles this mismatch in Compose. A direct test
with the bridge stopped showed that the generated app did not consume
the simulator scan.

**Spin configuration interface mismatch.** RoboChart declares the typed
event ``spinConfig : SpinConfig`` in ``Adaptation.rct`` and ``Control.rct``.
The wrapper module in ``Turtlebot.rct`` connects it from Adaptation to
Control. The generated Execute node publishes an rpclpy knowledge
reference on its scoped ``spinConfig`` topic. The simulator listens on
``/spin_config`` for a JSON command list. The Compose bridge converts
the generated output to the simulator's topic and message format.
