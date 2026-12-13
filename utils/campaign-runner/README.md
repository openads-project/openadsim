# OpenADSim Campaign Runner

Runs OpenADSim many times with varied configurations, unattended, for example to record a dataset. A campaign file lists the variations; the runner starts one Compose project per run, waits for its end, decides whether the run is usable, and records what was run.

```bash
utils/campaign-runner/campaign.py run utils/campaigns/examples/carla-recording.yml --dry-run   # list the runs, start nothing
utils/campaign-runner/campaign.py run utils/campaigns/examples/carla-recording.yml
utils/campaign-runner/campaign.py run <campaign file> --only noon__1                         # selected runs
```

It needs Python 3 with PyYAML (`python3-yaml`) and Docker Compose. Run it from any directory; paths are relative to the OpenADSim root. Started again, it continues with the runs that are not accepted yet. Ctrl+C stops the current run cleanly.

## Campaign file

```yaml
campaign: carla-recording-example          # name: letters, digits, '.', '_', '-'
output: campaigns/carla-recording-example  # optional, relative to the OpenADSim root; this is the default

base:                                      # every run
  env:                                     # over the checkout's .env
    COMPOSE_PROFILES: carla,carla-time-control,environment,no-perception,planning,dataset-recording
    SIM_TIME_MODE: gated
  params:                                  # parameter overlays: OpenADSim file -> values merged into it
    carla-simulation/simulation_time_controller/params.yml:
      stop_after_sim_s: 60.0

end:
  wall_timeout_s: 1800                     # optional, default 3600

accept:
  require: [ended_normally, no_gate_timeouts, all_joined]   # optional, this is the default

axes:                                      # each axis: named values with env and params, or a plain list
  weather:
    noon: {env: {WEATHER: ClearNoon}}
    sunset: {env: {WEATHER: WetCloudySunset}}
  repetition: [1, 2]

matrix:                                    # optional; default: every combination
  - {weather: "*", repetition: [1]}        # per entry a cartesian product; "*" = every value
```

- A run is one combination of axis values. Its id joins the value names in the order of `axes` (`noon__1`), so the same file always gives the same ids.
- Values are applied in this order: the checkout's `.env`, `base`, the axis values in the order of `axes`, the derived variables (`CARLA_BRIDGE_PASSIVE` from `carla-time-control`, as the Configuration GUI sets it), and the runner's own (`DATA_DIRECTORY`, `COMPOSE_PROJECT_NAME`, `COMPOSE_FILE`).
- `${<axis>}`, `${campaign}` and `${run}` in values are replaced by the run's values, for example `seed: ${seed}`.
- **Parameter overlays**: the runner writes a copy of the file with the values merged into it (under `ros__parameters` in ROS parameter files; mappings merged, everything else replaced) to the run directory, and mounts the copy at the container path of the original. A file that no service of the run mounts is an error. A list or a string such as `gate_topics` is replaced as a whole.
- YAML `on`, `off`, `yes` and `no` stay strings, as in ROS parameter files.

## One run

1. Move an earlier attempt of the run to `attempts/<run id>/<n>/`, and create `runs/<run id>/`, which becomes `DATA_DIRECTORY`.
2. Write the overlays and `compose.override.yml`.
3. `docker compose down` (every profile), then `up -d` with the display services (RViz, `carla-manual-control`) scaled to 0. The Compose project is `campaign-<campaign>`.
4. Wait for the end: the controller writes `clock_summary.json` after `stop_after_sim_s`. A run also ends when `wall_timeout_s` passes, or when the controller or the recorder exits.
5. Stop the recorder (within its grace period of 40 s, so that the bag is closed), save the logs, `docker compose down`.
6. Decide the outcome and write `run.json`; update `index.json`.

A run needs time control (`carla-time-control` or `sumo-time-control`), because it ends with the controller's `stop_after_sim_s`. With `dataset-recording`, use `SIM_TIME_MODE=gated` (with CARLA also `CARLA_CONGESTION_CONTROL=block`) and add the recorded topics that must be complete to the controller's `gate_topics` (see the example).

## Outcome

A run is `accepted` if every rule in `accept.require` holds, otherwise `failed`, with the rules that do not hold:

| Rule | Holds when |
| --- | --- |
| `ended_normally` | the main phase ended (`clock_summary.json`), the controller did not abort, and the recorder, if it ran, exited with 0 |
| `no_gate_timeouts` | no gate member timed out (`clock_summary.json`) |
| `all_joined` | every gate member reported during the join (`gate_not_joined` empty) |
| `lockstep` | one CARLA frame per step (`carla_frames_per_step` max 1) |

## Output

```
campaigns/<campaign>/
  campaign.yml              copy of the campaign file
  index.json                per run: outcome, failed rules, end reason, attempts
  runs/<run id>/
    run.json                axes, environment, overlays, git commit of the checkout, images, wall time, outcome
    commands.log            the runner's Compose commands
    compose.log             the services' logs
    compose.override.yml, overlays/…
    clock_summary.json      simulation_time_controller
    dataset/                simulation_data_recorder (MCAP and metadata.yaml)
  attempts/<run id>/<n>/    earlier attempts
```

`campaigns/` is ignored by git. Files written by the containers belong to root.

## Not yet

Retries within one start, the Configuration GUI's checks as a preflight, parallel runs on several GPUs, run types for the scenario runner and the leaderboard, and reports.

## Tests

```bash
cd utils/campaign-runner && python3 -m unittest discover -s tests
```
