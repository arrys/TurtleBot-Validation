# TurtleBot Navigation

This project tests how architecture descriptions are transformed into a TurtleBot that uses a lidar to find its way.

![TurtleBot4 simulator dashboard with the robot map and live lidar scan](docs/_static/screenshots/dashboard.png)

RoboTransform turns the RoboChart models into AADL models. The AADL models are then turned into Python code. The simulator lets us test the code without a real robot.

- [RoboChart models](https://github.com/UoY-RoboStar/navigation-case-study)
- [RoboTransform](https://github.com/arrys/RoboTransform)
- [TurtleBot lidar simulator](https://github.com/saharnn96/Turtlebot_LidarOcclusion_Simulator)
- [Example Python project](https://github.com/saharnn96/rpio-HelloWorldv5/tree/77333b6f69f92f4d2ae8298927edeb7a13267955)

## Convert RoboChart to AADL and Python

Run in WSL with uv and SSH access to the model and converter repositories.

```bash
bash pull-models.sh
uv run --locked turtlebot-to-aadl
uv run --locked turtlebot-to-python
```

The AADL files go in `output/aadl` and the Python files go in `output/python`. See the [Sphinx guide](docs/index.rst) to run the generated app with the lidar simulator.

## Run the simulator

After generating the Python files, run these commands in WSL. You need Docker and SSH access to the simulator repository.

```bash
uv sync --locked --group sim
git clone git@github.com:saharnn96/Turtlebot_LidarOcclusion_Simulator.git output/lidar-simulator
git -C output/lidar-simulator checkout --detach cad7010f3fa0df63a4cc3a110d1834a947e94e7e
docker run --rm -d --name turtlebot-validation-redis -p 127.0.0.1:6379:6379 redis:7.4-alpine
```

Run one command per terminal from the repository root.

```bash
uv run --no-sync python output/python/main.py
uv run --no-sync turtlebot-bridge
uv run --no-sync turtlebot-simulator output/lidar-simulator/dash_turtlebotsim.py
```

Open [the dashboard](http://127.0.0.1:8050), turn on **LiDAR Occlusion**, and start **Random Walk**. When finished, stop the three commands and run `docker stop turtlebot-validation-redis`.
