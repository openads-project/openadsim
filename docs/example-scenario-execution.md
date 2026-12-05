# Example: *Scenario Execution*

Scenario execution allows the behavior of a system under test, such as OpenADStack, to be assessed within a defined traffic situation. It enables reproducible functional tests, safety analyses, and regression testing.

The default is the complete agentic **[Campus clockwise](../scenarios/agentic/README.md)** scenario: 1.5 laps (~4.7 km) with 17 traffic challenges on `campus`. It was created using AI agents; more details on the generation workflows will follow. It is selected by `SCENARIO_FILE` in the repository `.env` and by the `scenario-execution` GUI preset. To start it directly, follow [Run One Scenario Automatically](#run-one-scenario-automatically).

OpenADSim separates the simulated environment (background traffic and weather) from scenario execution through two independent profile groups:

| Group | Compose profiles | Use case |
| --- | --- | --- |
| Environment | `no-environment`, `environment` | Disable or generate random background traffic and weather |
| Execution | `no-testing`, `manual-testing`, `automated-testing` | Select scenarios in RViz or run a configured scenario automatically |

The CARLA default is `environment` together with `manual-testing`. The scenario-execution example uses `no-environment` together with `automated-testing` so unrelated random actors and changing weather do not affect reproducible runs.

In the Configuration GUI, background traffic (`TRAFFIC`) and weather (`WEATHER`) are part of the scenario settings, and the environment profile follows them. A scenario takes precedence where it defines the environment itself: an OpenSCENARIO `EnvironmentAction` sets the weather when the scenario starts, and the weather cycle (`WEATHER=Cycle`) then pauses. A scenario without an `EnvironmentAction` keeps the weather of `WEATHER`. Background traffic drives alongside the scenario's actors.

> [!IMPORTANT]
> Scenario execution using OpenSCENARIO is currently supported only with CARLA. Make sure that the [OpenADS system requirements](https://openads-project.github.io/start/start.html#requirements) are met before starting.

## How It Works

An [ASAM OpenSCENARIO](https://www.asam.net/standards/detail/openscenario-xml/) (`.xosc`) file references a map and defines participants, actions, triggers, and test end conditions. The [CARLA scenario runner](https://github.com/openads-project/carla-scenario-runner) coordinates the scenario actors while [OpenADStack](https://github.com/openads-project/openadstack) controls the `ego_vehicle` in closed loop.

The supplied scenarios assign the [`ros_vehicle_control_route_action.py`](https://github.com/openads-project/carla-scenario-runner/blob/main/srunner/scenariomanager/actorcontrols/ros_vehicle_control_route_action.py) controller to the ego vehicle. This controller forwards the route defined in OpenSCENARIO to OpenADStack and sets the initial position and speed.

OpenSCENARIO does not define test criteria, but the CARLA scenario runner evaluates `StopTrigger` conditions with predefined names, such as collision, wrong-lane, red-light, or driven-distance criteria, and prints the result through the scenario runner.

## Demo Scenarios

Demo scenarios are stored in [`scenarios`](https://github.com/openads-project/openadsim/tree/main/scenarios). Five use `campus`, one uses `aldenhoven`, and one uses a synthetic OpenDRIVE map. `campus` and `aldenhoven` are two of the prebuilt CARLA maps included with OpenADSim.

| Scenario | Map | Content | Source |
| --- | --- | --- | --- |
| **[`campus_clockwise.xosc`](../scenarios/agentic/README.md) (default)** | `campus` | Complete 4.7 km drive with 17 challenges, including vehicles, cyclists, pedestrians, a roundabout, and a bus stop | [AI agents](../scenarios/agentic/README.md) |
| `campus_following.xosc` | `campus` | Following a vehicle on a straight route | [scenario.generator](https://scenario.center/generator) |
| `campus_intersecting_with_vehicle_from_left.xosc` | `campus` | Interaction with a vehicle approaching from the left | [scenario.generator](https://scenario.center/generator) |
| `campus_merging_following_with_cyclist_from_right.xosc` | `campus` | Merging and following a cyclist approaching from the right | [scenario.generator](https://scenario.center/generator) |
| `campus_turning_left.xosc` | `campus` | Ego left-turn route | [simple-scenario](https://github.com/ika-rwth-aachen/simple-scenario) |
| `atc_turn_left_intersecting_vehicle_from_left_turning_left.xosc` | `aldenhoven` | Left turn with an intersecting vehicle from the left | [simple-scenario](https://github.com/ika-rwth-aachen/simple-scenario) |
| `synthetic_curve_cut_in.xosc` | Custom `synthetic_curve_cut_in.xodr` | Vehicle cut-in on a curved road | [simple-scenario](https://github.com/ika-rwth-aachen/simple-scenario) |

The scenarios can be used as templates or replaced with compatible OpenSCENARIO files. Authoring tools such as [simple-scenario](https://github.com/ika-rwth-aachen/simple-scenario) and [scenario.generator](https://scenario.center/generator) support the creation of individual concrete scenarios. Real-world scenarios can also be explored using [scenario.center](https://scenario.center).

> [!NOTE]
> **Extending the workflow with [scenario.center](https://scenario.center/)**
>
> While the scenario generation tools above focus on individual scenarios, scenario.center covers the preceding steps of a scenario-based evaluation workflow. It derives scenario concepts from real-world traffic observations and supports scenario identification, analysis, comparison, and structured storage in a searchable database. Coverage, occurrence likelihood, and risk information help select relevant cases and build representative test catalogs. Compatible concrete OpenSCENARIO and OpenDRIVE files can then be incorporated into OpenADSim workflows.

## Import and Validate Custom Scenarios

Use **Import scenario** in the Configuration GUI to upload an `.xosc` file, plus `.xodr` and Lanelet2 `.osm` files for custom maps. **Validate and import** checks compatibility, adapts a copy for OpenADSim, and selects the imported scenario and map. In addition, all scenarios are also checked automatically before execution. For CLI usage and details, see the [scenario-checker documentation](https://github.com/openads-project/openadsim/blob/main/utils/scenario-checker/README.md).

## Manual Scenario Execution Using RViz

Manual mode lets you select, start, and repeat scenarios through RViz. OpenADStack controls the `ego_vehicle`, while the CARLA scenario runner controls the other scenario participants.

> [!IMPORTANT]
> Before starting a scenario in RViz, make sure the ego vehicle is stationary and no route is active. Ensure that OpenADStack has control and  manual control is deactivated.

1. Configure and start OpenADSim from the repository root:

   ```bash
   COMPOSE_PROFILES=carla,no-environment,manual-testing,no-perception,planning \
   docker compose up -d
   ```

   The same profiles can alternatively be selected in the Configuration GUI.

2. In the RViz `CarlaControl` panel, choose a scenario from the drop-down list and execute it. The list only contains scenarios that match the active map. Inspect the execution in RViz and CARLA; scenarios can be selected and re-executed without restarting the complete setup.

   ![Scenario selection in the RViz CarlaControl panel](./assets/scenario-selection.png)

3. Stop the simulation when finished:

   ```bash
   docker compose down
   ```

## Automated Scenario Execution

### Run One Scenario Automatically

The `automated-testing` profile starts `SCENARIO_FILE` immediately and reports the scenario-runner result to the console. The selected map must match `RoadNetwork/LogicFile` in the scenario.

1. Configure and start OpenADSim from the repository root:

   ```bash
   COMPOSE_PROFILES=carla,no-environment,automated-testing,no-perception,planning \
   SCENARIO_FILE=scenarios/agentic/campus_clockwise.xosc \
   MAP=campus TRAFFIC=none WEATHER=MapDefault \
   docker compose up -d
   ```

   Alternatively, apply the `scenario-execution` preset in the Configuration GUI. It selects the complete Campus clockwise scenario on the prebuilt `campus` map with background traffic disabled. The scenario finishes at its destination or after 1200 seconds of simulation time.

2. Follow the scenario-runner output until the test has finished:

   ```bash
   docker compose logs --follow carla-scenario-runner-ros-automated-testing
   ```

3. Stop the simulation:

   ```bash
   docker compose down
   ```

### Execute Multiple Scenarios

[`scenario-execution.py`](../examples/scenario-execution/scenario-execution.py) runs a set of `.xosc` files sequentially and restarts all Compose services between scenarios. This isolates every run and allows maps, vehicles, and sensors to vary within one testing campaign.

```bash
./examples/scenario-execution/scenario-execution.py \
  -c examples/scenario-execution/example.json
```

The required `-c FILE` provides the complete simulation environment and the repository `.env` is not loaded. Use [`example.json`](../examples/scenario-execution/example.json) as a template. Its top-level `env` applies globally, while ordered `scenario` or `match` rules override individual values. Every effective `COMPOSE_PROFILES` value must contain `carla` and `automated-testing` and must not contain `sumo` or `manual-testing`.

> [!NOTE]
> Run `./examples/scenario-execution/scenario-execution.py -h` for all available options.

For traceability, results and the effective environment are stored separately for each scenario execution:

```text
examples/scenario-execution/scenario-data/<scenario-name>__<YYYYMMDDTHHMMSSZ>/
├── environment.json  # effective JSON and runner-derived environment
├── compose.log       # complete Docker Compose output
├── scenario.log      # scenario-runner output and evaluation
├── bags/             # ROS bags, when a bag-recorder service is enabled
└── op/               # Omega-Prime output created with -o
```

The [Omega-Prime](https://github.com/ika-rwth-aachen/omega-prime) output generated by the automated scenario execution described above allows recorded runs to be validated, visualized, compared, and evaluated using interaction metrics such as PET, TTC, and THW. Omega-Prime represents dynamic objects, maps, and environmental data in a common format based on the [Open Simulation Interface](https://www.asam.net/standards/detail/osi/) and also serves as a data-compatibility layer in [scenario.center](https://scenario.center/).

## Scaling with OpenADScale

OpenADScale enables scalable, scenario-based testing of large scenario catalogs on multi-node Kubernetes clusters, as described in [*Scalable Distributed Simulation-Based Testing for Automated Driving Systems*](https://arxiv.org/abs/2608.20904). Simulation runs can be distributed across multiple machines and executed in parallel, moving beyond the local, sequential Docker Compose workflow.

> [!NOTE]
> OpenADScale is not yet publicly available. If you are interested, please contact us through [OpenADS support](https://openads-project.github.io/support/support.html).

To create these distributed simulation environments, OpenADScale uses the published OpenADService [Helm Charts](https://helm.sh/docs/topics/charts/) to deploy all services required for a simulation. [Helmfile](https://helmfile.readthedocs.io/en/stable/) combines the individual charts and their configuration into a complete, reproducible OpenADSim deployment. This makes it possible to define service versions, simulation settings, and Kubernetes resources consistently for an entire execution campaign.

[Argo Workflows](https://argoproj.github.io/workflows/) then orchestrates the campaign lifecycle on Kubernetes: it provisions an isolated simulation environment for each scenario, starts and monitors the run, collects logs and results, and releases the resources after completion.
