# Configuration

This overview is a compact reference for all available Docker Compose profiles and `.env` variables. The basic workflow for configuring and running simulations, along with concrete examples, is described in [Getting Started](./getting-started.md).

The recommended way to edit the configuration is the Configuration GUI. It exposes the same variables listed below, applies presets, validates the configuration, and writes valid changes back to `.env`:

```bash
xhost +local:
docker compose up -d gui
```

When X11 access is available, the Configuration GUI opens automatically. Otherwise, open [http://localhost:8501](http://localhost:8501) manually.

## Environment Variables

Environment variables are key-value settings that configure the Docker Compose setup. Some of them are also passed into the containers, but their main role in this repository is to select profiles, maps, vehicles, scenarios, overrides, and optional runtime behavior without editing the Compose files directly.

All variables below can be set through the Configuration GUI or manually in `.env`.

| Variable | Purpose / Impact | Typical Values |
| ------ | ------ | ------ |
| `COMPOSE_PROFILES` | Selected functional groups for simulation, environment (traffic and weather), testing, perception, and planning. | `carla,environment,manual-testing,no-perception,planning`, `sumo,no-perception,planning` |
| `COMPOSE_FILE` | Compose file chain. Examples override the standard `docker-compose.yml` with a more specialized file. | `docker-compose.yml:examples/cooperative-perception/docker-compose.override.yml` |
| `VEHICLE` | Vehicle profile for sensor frames (URDF), parameters, and controller tuning. Mostly relevant for CARLA. | `karl`, `shuttle` |
| `SENSORS` | Comma-separated list of CARLA sensor layout files to be used when spawning objects. SUMO does not use sensor layouts. | `global-sensors.json,karl-minimal.json`,`rita-minimal.json` |
| `MAP` | Selected prebuilt map. Leave empty when using custom OpenDRIVE mode. | CARLA: `aldenhoven`, `campus`, `Town10HD_Opt`; SUMO: `campus` |
| `SPAWN_POINT` | Ego spawn point, given as `x,y,z,heading` in simulation map coordinates, or as `lat,lon,altitude,heading` when suffixed with `wgs84`. CARLA: leave empty for a random spawn point. SUMO: required. | `50.787510,6.045938,260.0,90.0,wgs84`, `-1.0,-154.0,1.0,238.0` |
| `CUSTOM_OPENDRIVE` | Custom *OpenDRIVE* (`.xodr`) map for CARLA standalone map mode. Not supported for SUMO. | `custom.xodr` |
| `CUSTOM_LANELET` | Matching Lanelet2 `.osm` map for route planning and map server. Required with custom OpenDRIVE. | `custom.osm` |
| `ORIGIN_LAT` | GPS origin latitude for a custom Lanelet2 map frame. Set together with `ORIGIN_LON` or leave both empty. | `50.782329` |
| `ORIGIN_LON` | GPS origin longitude for a custom Lanelet2 map frame. Set together with `ORIGIN_LAT` or leave both empty. | `6.070377` |
| `LANELET_RELOAD` | `true` derives the Lanelet2 map from the simulation map; `false` uses `CUSTOM_LANELET`. Set automatically by the Configuration GUI. | `true`, `false` |
| `SCENARIO_FILE` | *OpenSCENARIO* file executed directly using the CARLA scenario runner within the `automated-testing` profile. The Configuration GUI filters available scenarios for the selected map and can validate/import custom scenario bundles. For sequential runs of multiple scenarios, use the [multi-scenario execution script](./example-scenario-execution.md#execute-multiple-scenarios). | `scenarios/scenario-generator/campus_following.xosc` |
| `TRAFFIC` | CARLA background traffic, spawned by `carla-client` as part of the `environment` profile: `none`, `light` (default, 30 vehicles and 10 walkers), `medium` (45 and 15) or `dense` (60 and 30). Vehicles and walkers spawn around the ego vehicle, none closer than 100 m, 70% within 200 m, and respawn near it once they are more than 500 m away. The traffic runs alongside a scenario. Every vehicle and walker costs the ROS bridge time in each simulation step, so `dense` can fall below real time (about 0.8 on the campus map). | `none`, `light`, `medium`, `dense` |
| `WEATHER` | CARLA weather, applied by `carla-client` as part of the `environment` profile. `MapDefault` (default) leaves the map's weather alone. `Cycle` runs a day/night cycle with passing storms. A fixed weather is `OpenADSAfternoon` or a [CARLA weather preset](https://carla.readthedocs.io/en/latest/python_api/#carlaweatherparameters). A scenario that sets its own weather (`EnvironmentAction`) overrides `WEATHER` when it starts; `Cycle` then pauses until the next map load. | `MapDefault`, `Cycle`, `OpenADSAfternoon`, `ClearNoon`, `WetCloudySunset` |
| `USE_SIM_TIME` | Enables ROS simulated time across the stack. Must stay `true` in this setup. | `true` |
| `CARLA_START_TIME` | Unix time in seconds that the CARLA simulation clock starts at, passed to the server as `-carla-start-time`. `-1` (default) starts it at the time the server starts, `0` at zero. The clock drives `/clock` and all ROS message stamps. V2X messages (CAM, CPM) need unix time, so should be kept non-zero for this use-case. | `-1`, `0`, `1767225600` |
| `ROS_TRACING` | Enables ROS 2 tracing for supported services. | `false`, `true` |
| `SIM_TIME_MODE` | Mode of the opt-in time control by [simulation_time_controller](https://github.com/openads-project/simulation_time_controller/blob/main/simulation_time_controller/README.md), which the `carla-time-control` or `sumo-time-control` profile starts; without one of them it has no effect. `realtime` (also when empty): fixed real-time factor, the system under test gets no extra time. `gated`: every step waits for the gate participants. `fast`: as fast as possible. | empty, `realtime`, `gated`, `fast` |
| `CARLA_BRIDGE_PASSIVE` | `true` lets simulation_time_controller tick CARLA alone; required together with the `carla-time-control` profile. Set by the Configuration GUI and `scenario-execution.py`. | `false`, `true` |
| `CARLA_CONGESTION_CONTROL` | What CARLA's ROS 2 publishers do when their Zenoh queue to the router is full. `drop` (default, also when empty): the message is lost, also on a reliable topic, and CARLA does not wait. `block`: the publisher waits until the message is sent, so that a step takes longer instead. Set `block` with `SIM_TIME_MODE=gated`: otherwise a gated run can miss camera frames, and the controller then waits for them until its gate timeout. With `block`, the Zenoh router disconnects a subscriber that reads none of CARLA's messages for 5 s. | `drop`, `block` |

## Service Profiles

`COMPOSE_PROFILES` selects functional groups from the included Docker Compose files. Depending on the selected value, services are enabled or omitted. Pick one compatible value per group.

| Group | Profiles | Compatibility / Effect |
| ------ | ------ | ------ |
| Simulation | `carla`, `sumo` | Selects the simulation backend. CARLA supports the full stack; SUMO is lightweight and more restricted. |
| Environment | `no-environment`, `environment` | Selects if CARLA gets background traffic and weather (`carla-client`) from `TRAFFIC` and `WEATHER`. The Configuration GUI selects `environment` as soon as `TRAFFIC` is not `none` or `WEATHER` is not `MapDefault`. Without it, the map keeps its own weather. SUMO always generates random traffic. |
| Testing | `no-testing`, `manual-testing`, `automated-testing` | CARLA only. `no-testing` starts no scenario runner, `manual-testing` controls scenarios manually through RViz, `automated-testing` starts the `SCENARIO_FILE` directly. |
| Perception | `no-perception`, `perception` | `perception` is CARLA only. SUMO must use `no-perception`. |
| Planning | `planning` | CARLA and SUMO support `planning`. |

CARLA uses one profile from both the Environment and Testing groups. Their defaults are `environment` and `manual-testing`. SUMO uses neither group.

Add `bag-recording` when ROS bag capture is required.

Add `carla-time-control` (with `carla`) or `sumo-time-control` (with `sumo`) to let [simulation_time_controller](https://github.com/openads-project/simulation_time_controller) control the simulation time; `SIM_TIME_MODE` selects the mode. The real-time factor (`auto` or 0.25 to 1.0), the gate members of `gated` (`gate_topics`, `gate_participants`, `name@P` for members that publish every P sim seconds), the timeouts and the duration are set in `carla-simulation/simulation_time_controller/params.yml` (`sumo-simulation/simulation_time_controller/params.yml` for SUMO). With `carla-time-control`, also set `CARLA_BRIDGE_PASSIVE=true`. The Configuration GUI and `scenario-execution.py` set the profile and `CARLA_BRIDGE_PASSIVE` together.

Add `dataset-recording` to record a dataset with [simulation_data_recorder](https://github.com/openads-project/simulation_data_recorder), with any simulator. It records the topics of `utils/simulation_data_recorder/params.yml` together with the run's configuration variables. For complete data, use it with `SIM_TIME_MODE=gated` (with CARLA also `CARLA_CONGESTION_CONTROL=block`) and add the topics you want to gate to `gate_topics` of the controller. The dataset goes to `output/dataset/` next to its Compose file, or to the run directory (`DATA_DIRECTORY`) under `scenario-execution.py`. An existing `dataset/` is not overwritten, so the recorder then exits with an error.

## Service Overview

The following overview lists the Docker Compose services involved in OpenADSim and shows which profiles activate them. Services marked *always* have no profile assigned and therefore start with every configuration.

<details>
<summary><strong>CARLA Simulation</strong></summary>

| Service | Profiles | Role |
| ------- | -------- | ---- |
| `carla-server` | `carla` | Offscreen CARLA backend; its native ROS 2 interface connects to the `zenoh-router` |
| `carla-ros-bridge` | `carla` | ROS 2 bridge; loads `MAP` or `CUSTOM_OPENDRIVE` |
| `carla-spawn-objects` | `carla` | Spawns ego vehicle and sensors from `SENSORS`; optional `SPAWN_POINT` |
| `carla.carla-converter` | `carla` | Generates stack-relevant ego, object, and map topics |
| `carla.simulation-adapter` | `carla` | Transforms CARLA data and coordinate frames for OpenADStack; optional Lanelet2 map selection via `LANELET_RELOAD` |
| `carla-ackermann-control` | `carla` | Applies Ackermann control commands to the ego vehicle |
| `carla-manual-control` | `carla` | Manual keyboard control of the vehicle |
| `carla-control-active-bridge` | `carla` | Reports whether stack control is active on `/control/active` by inverting the manual override state |
| `carla-client` | `environment` | Spawns background traffic from `TRAFFIC` and sets the weather from `WEATHER` |
| `carla-scenario-runner-ros-manual-testing` | `manual-testing` | Interactive scenario execution through RViz |
| `carla-scenario-runner-ros-automated-testing` | `automated-testing` | Direct scenario execution from `SCENARIO_FILE` |

</details>

<details>
<summary><strong>SUMO Simulation</strong></summary>

| Service | Profiles | Role |
| ------- | -------- | ---- |
| `sumo-interface` | `sumo` | Generates `EgoData`, `ObjectList`, and map information from SUMO |
| `sumo.simulation-adapter` | `sumo` | Transforms SUMO data and coordinate frames for OpenADStack; optional Lanelet2 map selection via `LANELET_RELOAD` |
| `sumo-control-active-bridge` | `sumo` | Reports whether stack control is active on `/control/active` by inverting the manual override state |

</details>

### OpenADStack

OpenADStack services, their roles, and interfaces are documented in the [OpenADStack functional architecture](https://github.com/openads-project/openadstack/blob/main/docs/functional-architecture.md).

<details>
<summary><strong>Monitoring and Tooling</strong></summary>

| Service | Profiles | Role |
| ------- | -------- | ---- |
| `monitoring.rviz-carla` | `carla` | RViz visualization with the CARLA display configuration |
| `monitoring.rviz-sumo` | `sumo` | RViz visualization with the SUMO display configuration |
| `monitoring.bag-recorder` | `bag-recording` | Optionally records ROS bags after the route topic becomes available |
| `simulation-data-recorder` | `dataset-recording` | Records a dataset ([simulation_data_recorder](https://github.com/openads-project/simulation_data_recorder)); `dataset/` goes to `output/` next to its Compose file, or to the run directory under `scenario-execution.py` |
| `carla.simulation-time-controller`, `sumo.simulation-time-controller` | `carla-time-control`, `sumo-time-control` | Tick master in the mode `SIM_TIME_MODE` ([simulation_time_controller](https://github.com/openads-project/simulation_time_controller)); `clock_summary.json` goes to `output/` next to its Compose file, or to the run directory under `scenario-execution.py` |
| `gui` | `gui` | Web-based Configuration GUI on port 8501 |

</details>
