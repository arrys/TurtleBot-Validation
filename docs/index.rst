TurtleBot Validation
====================

Convert the TurtleBot RoboChart model to AADL and then to Python with `RoboTransform
<https://github.com/arrys/RoboTransform>`_.

.. toctree::
   :maxdepth: 1

   status
   control-patch
   race-condition

Run these commands from the repository root in WSL. You need uv and SSH
access to the model and converter repositories.

.. code-block:: bash

   bash pull-models.sh
   uv run --locked turtlebot-to-aadl
   uv run --locked turtlebot-to-python

``turtlebot-to-aadl`` reads ``Turtlebot.rct`` and follows its imports. It writes the
AADL files, trace files, and ``model.aadl.json`` to ``output/aadl``. Use
``--model`` to select another root model or ``--output`` to change the output
directory.

The models import ``sequence_toolkit``, a built-in RoboChart package.
RoboTransform reports that it cannot find ``sequence_toolkit.rct`` in the
pulled folder and still generates AADL. The generated Python simulates the
sequence toolkit functions used by the navigation model.

Python output
-------------

``turtlebot-to-python`` reads the AADL bundle in ``output/aadl`` and
generates the Python application in ``output/python``. Use ``--model`` to
read another AADL bundle directory or a ``model.aadl.json`` file. Use
``--output`` to choose a different output directory.

The generated application has a ``main.py`` entry point, node code in
``nodes/``, and a ``requirements.txt`` that lists ``rpclpy``. It uses
separate event and message managers in ``config.json``. Compare the node
roles and communication settings with the `rpio-HelloWorldv5 example
<https://github.com/saharnn96/rpio-HelloWorldv5/tree/77333b6f69f92f4d2ae8298927edeb7a13267955>`_
and the `Navigation Case Study Realisation
<https://github.com/UoY-RoboStar/navigation-case-study/tree/main/Realisation>`_.

Run with the lidar simulator
----------------------------

.. figure:: _static/screenshots/dashboard.png
   :alt: TurtleBot4 simulator dashboard with controls, the robot map, and a full lidar scan

   The dashboard with lidar occlusion off.

Generate the AADL and Python files with the commands above. From the
repository root in WSL, check out the simulator once over SSH.

.. code-block:: bash

   git clone git@github.com:saharnn96/Turtlebot_LidarOcclusion_Simulator.git output/lidar-simulator
   git -C output/lidar-simulator checkout --detach cad7010f3fa0df63a4cc3a110d1834a947e94e7e

Start Redis, the generated app, the bridge, and the dashboard with
Docker Compose.

.. code-block:: bash

   docker compose up --build

Open the dashboard at ``http://127.0.0.1:8050``. Turn on lidar occlusion
and start a route on the map or enable random walk so the simulator sends
scans. When the generated app accepts an adaptation plan, the bridge
prints ``Sent generated spin plan`` and the dashboard switches to spin mode.
Press Ctrl+C to stop the stack. Run ``docker compose down`` to remove its
containers. To regenerate the app, stop the stack, rerun the model
conversion commands, and start Compose again. Compose mounts the
generated files read-only, so updated files are picked up on startup.

.. figure:: _static/screenshots/occluded-navigation.png
   :alt: Simulator dashboard with lidar occlusion enabled and a route on the map

   Random walk gives the simulator a route and produces scans along the way.

.. figure:: _static/screenshots/lidar-scan.png
   :alt: Polar lidar chart with readings visible in only a small sector

   With global occlusion enabled, only a small sector returns visible readings.

The bridge feeds scans into the generated Adaptation input because the
model's Control state machine has no scan handler. It sends the generated
Execute node's spin plan to the simulator. The upstream dashboard uses the
first command as its waypoint sweep. The bridge and dashboard launcher live
in this project's source tree, so you can regenerate ``output/python``.

Test the round trip
~~~~~~~~~~~~~~~~~~~

With the Compose stack stopped, run the host smoke test. It starts the
generated app and bridge, publishes an occluded scan
from the upstream simulator, and checks that the simulator applies the
generated plan. Logs go in ``output/simulator-smoke``.

.. code-block:: bash

   docker run --rm -d --name turtlebot-smoke-redis -p 127.0.0.1:6379:6379 redis:7.4-alpine
   uv run --locked --group sim python tests/simulator_smoke.py output/lidar-simulator/dash_turtlebotsim.py
   docker stop turtlebot-smoke-redis

Test the native lidar input
---------------------------

Regenerate the AADL and Python files and stop any running Compose stack.
Start the simulator in native mode with the bridge omitted.

.. code-block:: bash

   TURTLEBOT_NATIVE_LIDAR=1 docker compose up --build redis app simulator

The simulator publishes its original lidar sequence to the generated
platform port using rpclpy. The message ends at the Control process input.
The read-only Control state machine stays idle. Use the dashboard's
occlusion toggle and random walk to produce scans.

To check the boundary automatically, stop Compose and run the native smoke
test. It checks that Control receives the same sequence, remains idle,
and produces no scan or spin output.

.. code-block:: bash

   docker run --rm -d --name turtlebot-native-redis -p 127.0.0.1:6379:6379 redis:7.4-alpine
   uv run --locked --group sim python tests/native_lidar_smoke.py output/lidar-simulator/dash_turtlebotsim.py
   docker stop turtlebot-native-redis

Build the docs
--------------

Run the Sphinx build from the repository root.

.. code-block:: bash

   uv run --locked --only-group doc sphinx-build -W -b html docs docs/_build/html
