# OpenADSim Configuration GUI

The OpenADSim Configuration GUI is a Streamlit-based internal helper tool for configuring and controlling
the local OpenADSim Compose environment.

It can:

- load existing `.env` configurations and expose them as editable forms
- apply presets such as `scenario-execution` and `cooperative-perception`
- configure profiles, vehicle, sensors, map, scenario with background traffic and weather, and additional options
- record ROS bags of a run (see [ROS bag recording](#ros-bag-recording))
- validate and import OpenSCENARIO bundles with optional OpenDRIVE/Lanelet2 maps
- show scenarios and Lanelet2 files from the selected OpenDRIVE file's directory, additionally matching scenarios to their OpenDRIVE reference, while keeping OpenDRIVE maps freely selectable
- validate configuration dependencies and show warnings/errors
- automatically sync valid drafts back to `.env`
- run `docker compose up -d` and stop/remove running containers (with `docker compose down` while recording a bag)
- list Compose containers and monitor their current status

## ROS Bag Recording

The option "Record ROS Bag" under Additional Options adds the `bag-recording` profile. When executing in `automated-testing`, the bag file is stored in:

```text
openadstack/monitoring/volume/<scenario name>/rosbag2_<YYYY_MM_DD-HH_MM_SS>/
```

Recordings of scenario runs selected in RViz with the testing profile `manual-testing` are stored in `manual/`. Message timestamps use the simulation clock.

While a bag is recorded, Stop in the GUI runs `docker compose down` instead of `docker compose kill`, so the recorder can finish the MCAP file and write `metadata.yaml`.

Disclaimer: This Configuration GUI is `vibe-coded` in many places and is primarily a practical
convenience tool, not a polished product. Review outputs, validations and Docker
actions critically before using it in production or as a reference for robust
automation.
