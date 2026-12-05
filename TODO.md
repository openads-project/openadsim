# TODO – Issue #26: Doku, Versionen, Zenoh-Re-Release

Stand: 2026-12-05 · Branch `update/versions` · Issue: https://github.com/openads-project/openadsim/issues/26

Zenoh-Ziel für alle ROS-Images: **zenoh-c 1.10.1 / rmw_zenoh 0.2.13**. Alle neuen Releases seit dem 01.12. sind auf `rwthika/ros2:jazzy-ros-base-v26.11b` gebaut (= aktuelles `rwthika/ros2:jazzy`, per Layer-Vergleich geprüft).

## Offene Entscheidungen

- [ ] **Base-Image:** Die neuen Releases, scenario-runner PR #10 und openads-helm PR #30 nutzen `jazzy-ros-base-v26.11b`. Ursprünglich war `jazzy-ros-core-v26.11` angedacht, das aber rmw_zenoh 0.2.11 enthält. Das Router-Image ist im Compose-Template jetzt `jazzy-ros-base-v26.11b`, passend zu PR #30. Bestätigen oder auf `ros-core-v26.11b` umstellen.
- [ ] **carla-ros-bridge PR #24** (Klassifizierung von Fahrzeugen über den CARLA-`base_type`) ist nicht in `v1.0.0-1.0.1` enthalten (dort nur #22 und #23). Entscheiden: `v1.0.0-1.0.2` oder später.
- [ ] **Claude-Trailer in drei `main`-Commits** (`e2ce3f4`, `ecacb4c`, `140af2f`): Historie umschreiben (Force-Push, Tag `v0.3.0` verschieben, abhängige Branches rebasen) oder so lassen. Vorbereitet und geprüft, aber nicht ausgeführt.

## 1. Releases

### Bereits auf neuer Basis released

| Repo | Version | Eingebunden in |
| --- | --- | --- |
| carla-ros-bridge | `v1.0.0-1.0.1` (12-04) | openadsim (dieser Branch) |
| carla-scenario-runner | `v1.0.0-1.0.1` (11-27) | openadsim (dieser Branch) |

Komponenten, die nur über openadstack eingebunden werden (lanelet2_map_server, Tracker, Graph-Export, Trace-Analysis, Perception), sind in den openadstack-TODOs nachgehalten.

### Noch zu (re-)releasen

| Repo | Aktuell | Hinweis |
| --- | --- | --- |
| carla-simulator | `v1.0.0-1.0.1` (zenoh-c 1.8.0) | PR #9 (Draft): `CARLA_ZENOH_C_VERSION` auf 1.10.1 setzen, dann `v1.0.0-1.0.2` (Server, Server-Slim, Client, Charts, Compose) |
| carla_converter | `v1.4.0` | `v1.5.0` mit PR #9 (V2X), siehe Abschnitt 7 |
| simulation_adapter | `v1.5.0` | CARLA und SUMO |
| sumo_interface | `v1.1.1` | Repo nicht öffentlich. Dabei die SUMO-Version für die Doku auslesen (`sumo --version` im Image) |
| monitoring | `v26.10.20` | openadsim (control-active bridges, robot-state-publisher, RViz) und openadstack `monitoring/monitoring` |
| ackermann_trajectory_control | `v1.5.3` | |
| lanelet2_object_list_prediction | `v2.0.0` | |
| lanelet2_route_planning | `v2.1.0` | |
| simple_planner | `v1.5.0` | |
| trajectory_optimization | `v1.5.0` | Auf dem Branch `zenoh-base-image` den Login-Hack mit dem temporären GitLab-Image entfernen |
| omega-prime-ros (ika-rwth-aachen) | `v1.1.1` (05/2026) | Verwendet in `examples/scenario-execution/scenario-execution.py` |
| openads-helm zenoh-router chart | `0.2.10` | PR #30: Chart `0.2.13`, Image `jazzy-ros-base-v26.11b` |
| openads-helm triton-server chart | `26.05` | Chart `26.07` nötig, falls PR #44 (Triton `26.07`) gemergt wird |

- [ ] **omega-prime-ros** (ika-rwth-aachen, `v1.1.1` vom 05/2026, alte Basis) neu releasen und in `examples/scenario-execution/scenario-execution.py` anheben.
- [ ] Nach jedem Release Basis und Zenoh-Version prüfen (Layer-Vergleich gegen `rwthika/ros2:jazzy-ros-base-v26.11b`, wie oben).
- [ ] Optional: carla-scenario-runner PR #10 (Base-Image pinnen) mergen; für Zenoh ist kein Release nötig.

## 2. Auf diesem Branch erledigt

**openadsim** (`update/versions`)
- [x] CARLA-Komponenten auf `v1.0.0-1.0.1` mit dem neuen Artefakt-Naming (`…/compose/<deployment>:<tag>`, Images `carla-simulator/server-slim|client:<tag>`), Compose-Dateien neu gerendert
- [x] `deployment/chart-map.yaml`: Charts für carla-server/-client, die vier Bridge-Charts und scenario-runner auf `1.0.0-1.0.1` (ohne Suffix)
- [x] scenario.generator verlinkt (https://scenario.center/generator/), Platzhalter „will be released soon“ entfernt
- [x] `docs/assets/gui.png` neu (Reiter Configuration/Monitoring, Traffic/Weather unter Scenario, Host `/work/openadsim`)
- [x] `deployment/README.md`: Helmfile v1.8.6 (war schon vorhanden)

**openads-helm** (neuer Branch `update/helmfile-version` als Worktree unter `../openads-helm.worktrees/update-helmfile-version`)
- [x] Helmfile v1.1.7 auf v1.8.6 angehoben (GitHub-Workflow, GitLab-Template, README)

## 3. Nach den Releases in openadsim nachziehen

- [ ] carla-simulator `v1.0.0-1.0.2` (Overrides, chart-map)
- [ ] simulation_adapter, monitoring, sumo_interface, omega-prime-ros
- [ ] chart-map: zenoh-router `0.2.13`, triton-server `26.07`
- [ ] Submodul openadstack auf das nächste openadstack-Release (nach PR #44 und `update/versions`) anheben
- [ ] Parameter in openadsim beim Versionssprung nachziehen:
  - point_cloud_object_detection v4: `postprocessing.nms.*` und `preprocessing.point_feature.value_threshold` entfallen, `postprocessing.merging.{enabled,score_threshold}` kommen neu hinzu (`openadstack/perception/point_cloud_object_detection/params.yml`)
  - point_cloud_fusion v1.6: neue Blöcke `feature_calibration.*`, `object_motion_compensation.*` und `motion_compensation.deskewed_inputs` (`params_karl.yml`, `params_shuttle.yml`)
  - alle neu releasten Komponenten wieder gegen die Release-Defaults prüfen (`openadstack/*/*/params*.yml` in openadsim)
- [ ] Rendern (`render_compose_sources.py` für carla-simulation und sumo-simulation)

## 4. Doku

- [ ] Versionstabelle (getting-started, architecture/„Simulation Backends“, README-Badges): CARLA 1.0.0 (OpenADS `v1.0.0-1.0.x`, Unreal Engine 5.8), SUMO-Version, ROS 2 Jazzy, rmw_zenoh 0.2.13 / zenoh-c 1.10.1, Base-Image
- [ ] `docs/custom-integration.md`: eigene Dienste auf demselben Base-Image bzw. derselben Zenoh-Version bauen
- [ ] `.gitlab-ci.yml`: prüfen, ob `scenario-search-pattern: scenario.generator/**/*.xosc` den Ordner `scenarios/scenario-generator/` wirklich trifft

## 5. Screenshots

- [x] `gui.png`
- [ ] `manual-control.png`, `rviz.gif`, `scenario-selection.png` (RViz CarlaControl-Panel): nach carla-simulator `v1.0.0-1.0.2` und den Stack-Releases auf Display `:1` aufnehmen. Für `scenario-selection.png` muss jemand das Dropdown öffnen.
- [ ] README-Teaser (user-attachments) bleibt; optional erneuern

## 6. Separater MR: Szenarien aus openadscenarios (nicht in diesem PR)

openadscenarios (GitLab `fb-fi/scenarios/openadscenarios`) ist gemergt.
- [ ] `campus_clockwise` (xosc, png, README) übernehmen, z. B. nach `scenarios/openadscenarios/campus_clockwise/`, plus höchstens 1–2 Splits
- [ ] Bestehende Szenarien in openadsim mit dem aktuellen Stand in openadscenarios abgleichen (geänderte Dateien übernehmen)
- [ ] `campus_clockwise` auf CARLA 1.0 komplett durchfahren (wurde dort noch nie gefahren), RT-Faktor prüfen
- [ ] Doku: Tabelle in `example-scenario-execution.md`, Erwähnung in `getting-started.md`; Auswahl in der GUI prüfen (Filter nach Map)

## 7. Separater MR: V2X Cooperative Perception (nicht in diesem PR)

- [ ] carla_converter PR #9 mergen und `v1.5.0` releasen; in openadsim einbinden. Default-Parameter neu, mit `cam_actors: ""` und `cpm_actors: ""`
- [ ] Beispiel `examples/cooperative-perception`:
  - ros-bridge: `PUBLISH_ETSI_MESSAGES=true`. Prüfen, ob die RITA-Kreuzung Ampeln hat, sonst `INTEGRATE_ALL_JUNCTIONS=true`
  - Unix-Startzeit für CAM/CPM: Server-Option `-carla-start-time=<unix>` (seit `v1.0.0-1.0.0`) oder `START_UNIX_TIME_STAMP`
  - Converter-Parameter: `object_list_actors` und `cpm_actors` = srisu1..4, `cam_actors: ego_vehicle`, optional `cam_penetration_rate`
- [ ] RViz (`demo-minimal.rviz`, `demo-all.rviz`): CPM `/carla/carla_converter/<actor>/cpm`, CAM `/carla/carla_converter/<actor>/etsi_cam`, MAPEM `/carla/etsi/mapem`, SPATEM `/carla/etsi/spatem`; DENM entfernen. Lösung für CAM-Topics pro Fahrzeug finden. Prüfen, ob die ETSI-RViz-Plugins im monitoring-Image sind
- [ ] Doku `example-cooperative-perception.md`: Outlook „ETSI compliance“ wird umgesetzt; `collective-perception.png` neu; user-attachments-Bild (Zeile 38) durch eine Datei in `docs/assets` ersetzen

## 8. Abschluss

- [ ] PRs: openadsim (mit „Closes #26“), openads-helm `update/helmfile-version`
- [ ] CI grün: render-compose-sources, helmfile-oci mit Helmfile v1.8.6
- [ ] Testmatrix: CARLA manual-testing, automated-testing (Szenario), SUMO, Perception, Helm-Deployment
- [ ] Docs-Site neu bauen (`trigger-docs-rebuild`)
- [ ] `TODO.md` vor dem Merge entfernen
