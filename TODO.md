# TODO – openadsim#26

Target for all ROS images: zenoh-c 1.10.1 / rmw_zenoh 0.2.13 on `rwthika/ros2:jazzy-ros-base-v26.11b`.

## Releases

- [ ] carla-simulator `v1.0.0-1.0.2` (PR #9: zenoh-c 1.10.1)
- [ ] carla_converter `v1.5.0`
- [ ] sumo_interface `v2.1.0`: no tag or image on ghcr.io yet (docker-ros fails on `main`)
- [ ] openads-helm: triton-server chart `26.07`

## openadsim updates

- [ ] carla-simulator `v1.0.0-1.0.2`: overrides, re-render, chart-map, version table in `docs/architecture.md`
- [ ] carla_converter `v1.5.0`: override, re-render
- [ ] sumo_interface `v2.1.0`: check launch args and `params.yml` against the release, SUMO version in `docs/architecture.md`
- [ ] chart-map: triton-server `26.07`
- [ ] openadstack submodule to the new release
- [ ] check the remaining bumped components against their release defaults
- [ ] omega-prime-ros: test the conversion (`-o`) with the new stack (image has perception_msgs 1.1.0, stack 1.2.0; only `ObjectState` constants differ)

## Docs

- [ ] `docs/custom-integration.md`: build custom services on `jazzy-ros-base-v26.11b`
- [ ] `.gitlab-ci.yml`: check that `scenario.generator/**/*.xosc` matches `scenarios/scenario-generator/`


## Wrap-up

- [ ] PRs: openadsim (Closes #26), openads-helm `update/helmfile-version`
- [ ] test: CARLA manual and automated testing, SUMO, perception (model `v1.1.1-onnx-fp16`, karl-platform pcod params with `base_link`, `intensity` and `value_threshold` 100), Helm deployment
- [ ] rebuild docs site
- [ ] remove `TODO.md`
