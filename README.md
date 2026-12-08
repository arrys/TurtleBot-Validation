# TurtleBot Navigation

This project tests how architecture descriptions are transformed into a TurtleBot that uses a lidar to find its way.

RoboTransform turns the RoboChart models into AADL models. The AADL models are then turned into Python code. The simulator lets us test the code without a real robot.

- [RoboChart models](https://github.com/UoY-RoboStar/navigation-case-study)
- [RoboTransform](https://github.com/arrys/RoboTransform)
- [TurtleBot lidar simulator](https://github.com/saharnn96/Turtlebot_LidarOcclusion_Simulator)
- [Example Python project](https://github.com/saharnn96/rpio-HelloWorldv5/tree/77333b6f69f92f4d2ae8298927edeb7a13267955)

## Convert RoboChart to AADL

Run in WSL with uv and SSH access to the model and converter repositories.

```bash
bash pull-models.sh
uv run --locked turtlebot-to-aadl
```

The AADL files go in `output/aadl`. See the [Sphinx guide](docs/index.rst).
