TurtleBot Validation
====================

Convert the TurtleBot RoboChart model to AADL with `RoboTransform
<https://github.com/arrys/RoboTransform>`_.

Run these commands from the repository root in WSL. You need uv and SSH
access to the model and converter repositories.

.. code-block:: bash

   bash pull-models.sh
   uv run --locked turtlebot-to-aadl

The command reads ``Turtlebot.rct`` and follows its imports. It writes the
AADL files, trace files, and ``model.aadl.json`` to ``output/aadl``. Use
``--model`` to select another root model or ``--output`` to change the output
directory.

The upstream models import ``sequence_toolkit.rct``, which is missing from
the pulled folder. RoboTransform reports the missing import and generates
the bundle from the available models.

Run the Sphinx build from the repository root.

.. code-block:: bash

   uv run --locked --group doc sphinx-build -W -b html docs docs/_build/html
