# Lanelet2 maps for CARLA Town01 to Town07

Lanelet2 maps for the prebuilt CARLA maps `Town01_Opt` to `Town07_Opt`. The lanelet2 map server mounts this folder at `/data/maps-carla`; `carla-simulation/simulation_adapter/params_*.yml` selects the map that matches the loaded CARLA map. The maps of `Town10HD_Opt`, `aldenhoven` and `campus` come from the `lanelet2-maps` image.

## Source

[Lanelet2 maps for CARLA from the Autoware Foundation](https://bitbucket.org/carla-simulator/autoware-contents/src/master/maps/vector_maps/lanelet2/) (`synthetic-carla.lanelet2.town01-town07`). They use the same coordinates as the CARLA maps, with the geographic reference at latitude/longitude 0/0.

## Changes to the source maps

The maps were corrected because OpenADStack could not plan routes across gaps or with lane changes on them (steps 1 to 3, `Town03` to `Town07`) and its trajectory optimization found no solution in junctions and roundabouts (step 4, all maps). No lanelet was added or removed, existing node and way IDs were kept, and no boundary point moved by more than 0.11 m.

| Map | Closed gaps (lanelet → successor, gap) | Boundaries newly shared with the neighbour lane | Shared boundaries `dashed` / `solid` |
| --- | --- | --- | --- |
| Town03 | 11231 → 3008 (0.46 m), 10447 → 2548 (0.21 m), 10478 → 2555 (0.24 m) | 109 | 101 / 8 |
| Town04 | 30912 → 29499 (0.44 m) | 167 | 158 / 9 |
| Town05 | none | 6 (174 were already shared) | 169 / 11 |
| Town06 | none | 284 | 276 / 8 |
| Town07 | 9340 → 8440, 8576 → 9347, 7902 → 8214, 8146 → 7919, 8253 → 7919, 8479 → 9347, 8623 → 9347 (0.01 to 0.32 m) | none | none |

### 1. Closed gaps

Lanelet2 connects a lanelet to its successor only if both boundaries share their end and start nodes. Some lanelets ended a few decimetres before their successor and were therefore dead ends; routes across them failed.

- Found: every lanelet without a successor in the Lanelet2 routing graph (traffic rules `Germany`/`Vehicle`) for which another lanelet starts less than 1 m away, measured between left end and left start node and between right end and right start node. All 11 dead ends of the source maps are such gaps.
- Corrected: the left and right end nodes of the dead end were merged into the start nodes of the successor. Every reference to the old node was replaced, then the node was deleted.

### 2. Shared neighbour boundaries

Lanelet2 knows neighbour lanes only if they share one boundary linestring. In the source maps, neighbouring lanes of the same direction had geometrically identical but separate boundaries, so no route could contain a lane change.

- Found: for each lanelet A, every lanelet B within 0.5 m of the middle point of the right boundary of A. The right boundary of A and the left boundary of B count as identical if their start points and their end points are each less than 0.15 m apart and every point of each line lies less than 0.15 m from the other line. Pairs whose boundaries were already shared were only retagged (step 3).
- Corrected: in the lanelet relation of B, the left boundary was replaced by the right boundary way of A. The start and end nodes of the old left boundary of B were merged into those of the right boundary of A, so the connections to predecessors and successors remain. The old way and its no longer used nodes were deleted.

### 3. Line types from the CARLA lane markings

Lanelet2 allows a lane change only across a boundary whose type permits it; the source boundaries had no tags. Every shared boundary between lanes of the same direction got `type=line_thin` and `subtype=dashed` or `subtype=solid`, replacing existing `type`/`subtype` tags.

The subtype follows the lane markings of the CARLA 1.0 map:

- The OpenDRIVE map was exported from the CARLA server image (`world.get_map().to_opendrive()`) and loaded offline with `carla.Map(name, opendrive)`.
- For each pair, sample points at 20 %, 50 % and 80 % of the centerline of A and of B were converted to CARLA coordinates: x = longitude in radians × 6378137 m, y = −latitude in radians × 6378137 m.
- The CARLA driving-lane waypoint at each sample point was used if it lies less than 2 m from the point, its heading differs by less than 30° from the lanelet, and the right neighbour lane of the waypoint of A (`Waypoint.get_right_lane()`) is the lane of the waypoint of B.
- A sample votes `dashed` if `Waypoint.lane_change` allows a change to the right on A and to the left on B, otherwise `solid`. The majority of the valid samples decides. Pairs without a valid sample, almost all of them inside junctions, are `solid`.

### 4. Types of the remaining boundaries and road borders

The route planning of OpenADStack limits the drivable space on each side of the route at the first linestring that is not drivable, and a linestring without `type` is not drivable. In junctions and roundabouts, the untagged boundaries of overlapping lanelets crossed the lane of the route. The drivable space shrank to a few centimetres, and the trajectory optimization, which keeps the vehicle inside it as a hard constraint, found no solution.

| Map | Remaining boundaries `virtual` / `dashed` / `solid` | `road_border` ways (new nodes) |
| --- | --- | --- |
| Town01 | 196 / 52 / 0 | 160 (53) |
| Town02 | 136 / 40 / 0 | 112 (41) |
| Town03 | 394 / 0 / 200 | 558 (261) |
| Town04 | 412 / 55 / 123 | 500 (231) |
| Town05 | 408 / 40 / 164 | 394 (158) |
| Town06 | 190 / 5 / 161 | 351 (126) |
| Town07 | 414 / 36 / 102 | 371 (147) |

- Typed: every lanelet boundary without `type` got a type from the CARLA lane marking on its side. Samples are matched as in step 3; the marking is `Waypoint.left_lane_marking` or `Waypoint.right_lane_marking`. The boundary is `type=virtual` if most valid samples lie in a CARLA junction, no sample is valid or the marking is `NONE`. Otherwise it is `type=line_thin` with `subtype=dashed` for a broken line and `subtype=solid` for any other line. Each of these boundaries belongs to one lanelet only, so no lane change and no route changed.
- Road borders: a new way with `type=road_border` follows each stretch of a boundary, at least 1 m long, whose outside is not covered by any other lanelet. The outside is tested 0.2 m beyond the boundary every 0.5 m. The way uses the boundary nodes; a stretch end more than 0.3 m from a node got a new node on the boundary.

### Verification

- All maps load without errors and have no dead ends.
- Lane changes are possible from 202 lanelets in Town03, 216 in Town04, 322 in Town05 and 383 in Town06; before the correction, from none.
- Every point of an original boundary lies less than 0.11 m from the corrected boundary.
- Drivable space as computed by `lanelet2_route_planning` v2.1.0 (normal at the point, first non-drivable linestring on each side within 25 m), every 1 m along the centerline of every lanelet where it is at least 2.5 m wide: after step 4, no point has less than 1 m on one side; before step 4, 193 (Town02) to 2329 (Town05) points per map had less.

## Limitations

The maps have no traffic lights, traffic signs, right-of-way rules or speed limits (OpenADStack uses 50 km/h). Road borders mark the outer edge of the lanelets, not the CARLA curbs or sidewalks. Lanelets of a junction or roundabout overlap where lanes split or merge, as usual in Lanelet2. Ego route waypoints there can be matched to the wrong lane; see the ego requirements in `INSTRUCTIONS.md`.
