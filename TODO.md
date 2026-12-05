# TODO – openadsim#26

Target for all ROS images: zenoh-c 1.10.1 / rmw_zenoh 0.2.13 on `rwthika/ros2:jazzy-ros-base-v26.11b`.

## Releases

- [ ] carla-simulator `v1.0.0-1.0.2` (PR #9: zenoh-c 1.10.1)
- [ ] carla_converter `v1.5.0`
- [ ] simulation_adapter
- [ ] sumo_interface
- [ ] monitoring
- [ ] ackermann_trajectory_control, lanelet2_object_list_prediction, lanelet2_route_planning, simple_planner
- [ ] trajectory_optimization (drop the temporary GitLab base image)
- [ ] omega-prime-ros
- [ ] openads-helm: zenoh-router chart `0.2.13` (PR #30), triton-server chart `26.07`
- [ ] openadstack (see openadstack TODOs)

## openadsim updates

- [ ] carla-simulator `v1.0.0-1.0.2`: overrides, chart-map, version table in `docs/architecture.md`
- [ ] carla_converter, simulation_adapter, sumo_interface, monitoring
- [ ] omega-prime-ros in `examples/scenario-execution/scenario-execution.py`
- [ ] chart-map: zenoh-router `0.2.13`, triton-server `26.07`
- [ ] openadstack submodule to the new release
- [ ] params:
  - point_cloud_object_detection v4: drop `postprocessing.nms.*` and `preprocessing.point_feature.value_threshold`, add `postprocessing.merging.*`
  - point_cloud_fusion v1.6: add `feature_calibration.*`, `object_motion_compensation.*`, `motion_compensation.deskewed_inputs`
  - check all other bumped components against their release defaults
- [ ] re-render compose sources (carla-simulation, sumo-simulation)

## Docs

- [ ] `docs/custom-integration.md`: build custom services on `jazzy-ros-base-v26.11b`
- [ ] `.gitlab-ci.yml`: check that `scenario.generator/**/*.xosc` matches `scenarios/scenario-generator/`

## Screenshots

- [ ] `manual-control.png`, `rviz.gif`, `scenario-selection.png` after carla-simulator `v1.0.0-1.0.2` (the scenario dropdown needs a manual click)

## Wrap-up

- [ ] PRs: openadsim (Closes #26), openads-helm `update/helmfile-version`
- [ ] test: CARLA manual and automated testing, SUMO, perception, Helm deployment
- [ ] rebuild docs site
- [ ] remove `TODO.md`
