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
git clone git@github.com:saharnn96/Turtlebot_LidarOcclusion_Simulator.git output/lidar-simulator
git -C output/lidar-simulator checkout --detach cad7010f3fa0df63a4cc3a110d1834a947e94e7e
docker compose up --build
```

Open [the dashboard](http://127.0.0.1:8050), turn on **LiDAR Occlusion**, and start **Random Walk**. Stop the stack with Ctrl+C and run `docker compose down`. After regenerating the Python files, start the stack again.

See the [current validation status](docs/status.rst).
