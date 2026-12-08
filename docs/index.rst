TurtleBot Validation
====================

Convert the TurtleBot RoboChart model to AADL and then to Python with `RoboTransform
<https://github.com/arrys/RoboTransform>`_.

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

The upstream models import ``sequence_toolkit.rct``, which is missing from
the pulled folder. RoboTransform reports the missing import and generates
the bundle from the available models.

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
Running the generated application requires ``rpclpy`` and Redis. Simulator
integration requires matching the simulator's topics and data formats.

Build the docs
--------------

Run the Sphinx build from the repository root.

.. code-block:: bash

   uv run --locked --group doc sphinx-build -W -b html docs docs/_build/html
