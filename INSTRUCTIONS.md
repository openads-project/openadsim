# OpenSCENARIO requirements and feedback for OpenADSim

This document collects the feedback on each scenario delivery, one section per iteration, and the [Requirements](#requirements) for every delivery.

## Setup

The branch `scenario-import` of OpenADSim contains the Lanelet2 maps, the scenario checker and the ScenarioRunner setup for these scenarios. Clone it with its submodules:

```bash
git clone --recursive --branch scenario-import https://github.com/openads-project/openadsim.git
cd openadsim
```

Every scenario must pass the scenario checker, which imports it into `scenarios/custom-imports`. Then run it closed loop with OpenADStack; `MAP` is the map in `RoadNetwork/LogicFile`:

```bash
python3 utils/scenario-checker/scenario_checker.py import <scenario>.xosc \
  --output-root scenarios/custom-imports --name <name>

xhost +local:
COMPOSE_PROFILES=carla,no-environment,automated-testing,no-perception,planning \
SCENARIO_FILE=scenarios/custom-imports/<name>/<name>.xosc \
MAP=<map> \
docker compose up -d
docker compose logs --follow carla-scenario-runner-ros-automated-testing
docker compose down
```

[docs/example-scenario-execution.md](docs/example-scenario-execution.md) describes the setup in more detail.

## Iteration 1: RoadRunner OpenSCENARIO export

The following adaptations are required to run `roadrunner_original.xosc` in OpenADSim:

- Reference the installed map as `aldenhoven`.
- Identify the ego actor as `ego_vehicle` (normalized by the importer).
- Add initial `TeleportAction`s for both actors at the first trajectory vertex (same `x/y/z/h/p/r`; the importer raises `z` by 0.1 m itself).
- Move routing actions from `Init` into a **new, separate Story** that starts with the simulation (see below).
- Replace zero-distance position triggers with a practical tolerance, e.g. `distance <= 1.0 m`.
- Leave the existing `Story` (its Acts, triggers and `SpeedAction`s) unchanged.

### Routing Story

Use a separate `Story` placed before the existing one, starting at `SimulationTime > 0`. Do not add routes to existing Acts.

### Spatial trajectories

Convert each timeless `FollowTrajectoryAction` into an `AssignRouteAction`: one `<Waypoint routeStrategy="shortest">` per `Vertex`, same `WorldPosition`. ScenarioRunner supports `FollowTrajectoryAction` only with a `time` attribute on every `Vertex`, and timestamps would conflict with the scenario's `SpeedAction`s. That is why `AssignRouteAction` is used.

### Controllers

- Ego: do not add a `ControllerAction`. The importer assigns `ros_vehicle_control_route_action.py`.
- Cyclist: choose one of the following options:
  - Add no `ControllerAction`. The default `NpcVehicleControl` is used (CARLA physics; route points are projected onto the road).
  - Add a `ControllerAction` in `Init` with `<Property name="module" value="simple_vehicle_control"/>` (follows path and speed more precisely; reduced vehicle physics).

### Known limitation

`SpeedActionDynamics` is not supported by the current ScenarioRunner integration. Target speeds are applied immediately instead of following the requested dynamics.

## Iteration 2: AIGGREGATE concrete scenario samples

The maps, start positions and routes of the samples fit the CARLA towns, and the variants are proper parameter variations. The main points that need a different design are listed below; the [Requirements](#requirements) say what to do instead.

**Examples:** the copies `*_fixed.xosc` next to the samples run in OpenADSim and show the required structure. In places they deviate slightly from the designed scenarios, e.g. in start speeds, start triggers, end times and shifted routes.

| Finding | Scenarios | Effect in OpenADSim |
| --- | --- | --- |
| Ego route with 19 to 319 waypoints | all | Waypoints in junctions and roundabouts are matched to overlapping lanes, and the planned route loops (1.7 km instead of 120 m in `Aa_Type_2`); OpenADStack does not start |
| Ego starts at up to 99 km/h | all | Faster than OpenADStack drives (50 km/h) |
| No CARLA vehicle models | all | A 5.0 m car and an 8.0 m truck for every vehicle |
| Route gaps across curves and junctions (up to 134 m) in the routes of other actors | `Ab_*`, `B_*`, `C_*` | ScenarioRunner drives straight from waypoint to waypoint and cuts the curve, by up to 24 m |
| Routes end inside the scenario area | all | Actors stop there and block the ego |
| Actors start by simulation time | `C_Type_1` | OpenADStack reaches the junction 15 s later than designed, after the oncoming traffic |
| Scenario ends after 60 s | `Aa_Type_1`, `Ab_Type_2`, `B_*`, `C_Type_2`, `C_Type_3` | The ego does not reach its destination |
| esmini `ACCController` with `ActivateControllerAction` | `C_Type_2` | ScenarioRunner cannot load esmini controllers and turns `ActivateControllerAction` into the CARLA autopilot, which ignores the route and the speeds |
| `LaneChangeAction`s and `LaneOffsetAction`s | `Ab_Type_1`, `Ab_Type_2`, `B_Type_2`, `C_Type_2` | Replace the route, are mirrored or not held: bicycles change into the opposite lane, the ambulance drives into the guardrail |
| Pedestrian moved by `SpeedAction`s | `Ab_Type_3` | Not supported |
| `boolean` parameters without a value in `Init` | `B_Type_1` | 18 events never start |
| Traffic reaction story | `B_*`, `C_*` | Most events concern pairs that never share a lane; real-time factor 0.26 in `B_Type_1`; vehicles accelerate into slower ones |
| Routes along street lights, under a bridge and through cones | `B_*`, `C_Type_2`, `C_Type_3` | Trucks get stuck or hit the bridge |

Limits of OpenADStack:

- Traffic lights: it does not stop at red (no traffic lights in the Lanelet2 maps of `Town01_Opt` to `Town07_Opt`; on `Town10HD_Opt` only with the `perception` profile).
- Speed: at most 50 km/h.
- Cones and other props: not detected.
- Merging: it may change lanes directly in front of following traffic.

## Requirements

These apply to every delivery. The fixed copies of [Iteration 2](#iteration-2-aiggregate-concrete-scenario-samples) are working examples.

**Map:** `RoadNetwork/LogicFile` is `aldenhoven`, `campus`, `Town10HD_Opt` or one of `Town01_Opt` to `Town07_Opt`.

**Ego:**

- Name it `ego_vehicle` and give it no `ControllerAction`; OpenADStack drives it.
- Use an `AssignRouteAction` with the start, the destination and only the necessary support points: one in the target lane after each intended lane change, and one in the old lane behind obstacles that are not in the map (e.g. cones). No waypoints in junctions, roundabouts or where lanes split or merge.

**Triggers:** start the other actors by the ego position, with a `DistanceCondition` of the ego to a point on its path (e.g. within 5 m) or a `RelativeDistanceCondition` between the ego and the actor. OpenADStack drives slower than designed and waits at junctions; with `SimulationTimeCondition`s, encounters happen elsewhere or not at all. Use simulation time only for the end of the scenario, and leave the ego enough time to follow the slowest actor to its destination.

**Speeds:** start all actors at low speeds, the ego at most 30 km/h in towns and 50 km/h on motorways.

**Other actors:**

- Vehicle models: CARLA 1.0 blueprint names in `Vehicle/@name`, e.g. `vehicle.ue4.audi.tt`.
- Controller: `simple_vehicle_control` (recommended, XML as in the fixed copies) or none. `simple_vehicle_control` moves the vehicle exactly along its route at the target speed, so encounters and gaps between actors happen as designed. The default `NpcVehicleControl` drives with CARLA physics and does not slow down for curves; in `C_Type_1`, vehicles left the road at 64 km/h. No esmini controllers and no `consider_obstacles`. No `ActivateControllerAction`: ScenarioRunner turns it into the CARLA autopilot, which ignores the route and the speeds.
- Routes: with `routeStrategy="shortest"`, ScenarioRunner drives straight from waypoint to waypoint. Place the waypoints on the lane centre so that these straight lines stay in the lane: every 2 to 5 m in curves, junctions and lane changes; on straight sections, gaps do not matter. Continue the routes beyond the scenario area and keep them clear of roadside objects.
- Lane changes and lateral offsets: as route waypoints, not as `LaneChangeAction` or `LaneOffsetAction`.
- Pedestrians and replayed motion: a `FollowTrajectoryAction` with a `time` on every `Vertex`.

**Events and parameters:**

- Few conditions; ScenarioRunner evaluates every open condition in every step.
- Reaction events only for pairs that share a lane, with `TraveledDistanceCondition`s instead of lateral distances.
- ScenarioRunner keeps a condition fulfilled once it was true. A guard such as `X_Reacted == 0` therefore needs an `Act` of its own that starts on the actual trigger.
- `ParameterCondition`s only on `integer` parameters (`0`/`1`), set in `Init` with a `ParameterAction`.
- `SpeedActionDynamics` and `LaneOffsetActionDynamics` are ignored; target values apply at once.
