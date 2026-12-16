# Agentic scenario: Campus clockwise

[`campus_clockwise.xosc`](campus_clockwise.xosc) was created using AI agents. The ego vehicle drives 1.5 clockwise laps (~4.7 km) on the prebuilt CARLA `campus` map and encounters 17 traffic challenges. OpenADStack controls the ego vehicle; ScenarioRunner controls the other road users.

More details on the agent workflows for scenario generation and validation will follow.

| Setting | Value |
| --- | --- |
| Scenario | `scenarios/agentic/campus_clockwise.xosc` |
| Map | `campus` (prebuilt; no custom map files required) |
| Vehicle | `karl` |
| GUI preset | `scenario-execution` |
| End | Ego reaches its destination, or 1200 seconds of simulation time |
| Evaluation | Collision and driven-distance criteria |

From the OpenADSim repository root:

```bash
COMPOSE_PROFILES=carla,no-environment,automated-testing,no-perception,planning \
SCENARIO_FILE=scenarios/agentic/campus_clockwise.xosc \
MAP=campus TRAFFIC=none WEATHER=MapDefault \
docker compose up -d
```

Follow the result with `docker compose logs --follow carla-scenario-runner-ros-automated-testing`, then stop the simulation with `docker compose down`. For interactive selection in RViz and sequential execution, see [Scenario Execution](../../docs/example-scenario-execution.md).

![Campus clockwise route and challenges](campus_clockwise.png)

The first lap contains basic interactions; the second adds tighter gaps and more complex conflicts. The route includes yielding at a roundabout, following and braking behind vehicles, oncoming traffic, cyclists on bike lanes, a bus stop with passengers, a crossing pedestrian, and an obstructing van. Parked vehicles and pedestrians on sidewalks are part of the scenario itself.

