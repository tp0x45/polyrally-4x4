# Track Design — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current stage catalogue

The nine stages are Speedway III, Stunt Park III, Rallycross Proving Ground, Durmitor Snow Pass, Adriatic Coastal GP, Lovćen Hill Climb, Skadar Gravel Rally, Morača Canyon and Extreme Trail II. Speedway has two banked sectors and Park is a single continuous circuit. The fictional Coastal GP replaces the former coastal route. LAN Free Drive supports Speedway, Park, Rallycross and Coastal GP; mixed LAN Quick Race is available on Rallycross and Coastal GP. See [Manual](MANUAL.md) for current modes and [Track elements](TRACK_ELEMENTS.md) for implemented geometry.

## Historical design and implementation notes

### v0.13.0 status

All nine stage definitions unchanged; no new geometry. Repeated static audit and 42 solo AI finishes match v0.12.6. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 — multiplayer venues only

All nine track definitions and route revisions are identical to v0.12.6. Coastal GP joins Rallycross as a validated closed LAN Quick Race venue; Speedway/Park remain Free Drive due to loop CPU validation. No additional roads, geometry or stunt modifications.

### v0.12.6 — actual coastal circuit

![Actual coastal circuit, landmark groups and elevation](docs/images/diagrams/world_experience_0126.svg)

Adriatic Coastal GP replaces the fifth menu slot. 2,676.7 m closed road, width 12 m, 22 ordered checkpoints, no intersections, 9.45 m elevation range, grades -4.96/+2.55 percent, minimum sampled curvature radius 24.45 m. Authored west shoreline, flat canal bridge deck at 8 m with approximate side contacts, 80 m open-ended tunnel at 12 m with wall contacts. 68 landmark props plus guideposts and start gate. Asphalt with a gravel village sector; no new ramps or loops. [Historical Rallycross and Skadar samples](docs/data/rally_0117.json) are available for comparison. Six retained non-stunt routes have new landmark groups/pacenotes; no road or surface changes. [World audit](docs/data/world_audit_v0_12_6.json) · [Comparison against v0.12.5](docs/data/experience_comparison_0126.json).

### v0.12.5 — actual revised geometry

| Stage | Length | Width | Roads | Ramps | Loops | Ordered gates |
|---|---:|---:|---:|---:|---:|---:|
| Speedway III | 2302.4 m | 13 m | 1 | 4 | 2 | 22 |
| Park III | 2114.0 m | 15 m | 1 | 3 | 2 | 18 (Stunt Lap) |

The Speedway banks occupy two approximately 195 m sectors, including transitions, up to 25 degrees. Park III contains no transverse connectors or self-crossings. Old alley/pad routes are removed from selection, and old records are not reused. The other seven locations are unmodified. [Actual map and section](docs/images/diagrams/banking_park_0125.svg).

### v0.12.4 design direction

[Banking and new track concepts](TRACK_ELEMENTS.md) describe the planned Speedway III and coastal replacement. No route changes in this release.

### v0.12.3 status

LAN Quick Race uses the existing Rallycross main route, staggered grid and nine directional gates. All nine locations and solo record namespaces remain unchanged. No Speedway race AI yet; Free Drive remains available there.

### Historical v0.12.2 status

No geometry revisions. LAN restart uses existing four-slot spawns on the same three Free Drive stages; no new record namespaces. See [LAN guide](MULTIPLAYER.md).

### v0.12.1 status

All nine stage layouts are unchanged. LAN Free Drive currently supports Stunt Park II, Speedway II and Rallycross with four validated spawn poses; other six stages remain single-player. See [LAN guide](MULTIPLAYER.md).

### Historical v0.12.0 status

The existing driving step is extracted into `vehicle_dynamics.py` and used by single player. A separate headless four-slot simulator and symmetric planar contact model prepare LAN. Stage geometry, normal single-player controls, legacy AI, records and audio remain unchanged. No playable multiplayer yet. See [Architecture](ARCHITECTURE.md) and [Multiplayer](MULTIPLAYER.md). Earlier release notes below are historical.


Each stage in `world.py` has an id, title, native surface, roads, scenery, routes, pacenotes and TV cameras. Roads define `points` in metres (X, Y, Z), `width`, `loop`, and per-segment surface. `_road()` generates a Catmull–Rom centerline from control points; `prepare_road()` caches edge offsets and segment slopes. `prepare_ground()` creates spatial buckets and terrain cache. Secondary roads should be at consistent elevation at intersections. Ramps and loops use local coordinates rotated by optional `yaw` (radians).

### Historical Speedway II (v0.11.6)

A 2.30 km closed course, 13 m wide, with four ramps (two major, two rhythm), two split-lane loops (13 m and 11 m radius), north-side chicane, open tunnel, mud and gravel sectors, raised canal bridge, grandstand and 22 mandatory directional gates. There are no intersecting side roads. The finish is just before the start. The same course now supports Quick Race with 1, 3 or 5 laps and up to three opponents. Solo timed runs remain one lap. The previous playground remains the second location, not a forced race route.

![Speedway II, Stunt Park II and Extreme Trail II — actual authored routes and programmed pace](docs/images/diagrams/expansion_layouts.svg)

Road surfaces are per-segment; off-road mud region polygons are shared by rendering and physics, and clipped against the terrain triangles at initialization. Directional gates have a lateral tolerance of half road width + 1.5 m; the course corridor permits half road width + 2.5 m and 0.75 s continuous excursion before marking the run unranked. Passing gates in order and completing the mandatory jump and loop are required for ranked finish. This is not a swept barrier or full anti-cheat solution.

### Historical Stunt Park II — functional zones (v0.11.6)

Six roads: outer lap, Jump Alley, Loop Alley, South connector, North connector, and a 54 m wide gravel drift/battle pad. Remove the middle connector and replace the narrow rolling hill trail with an open practice zone. The eastern skills area contains mud, cones and rocks. Five routes: default Free Drive, original outer lap, Drift Pad Free Drive, Jump Alley Sprint, Loop Alley Sprint. No multiplayer yet. The park is still a connected driving sandbox, not a separate physics world.

Solid props are prepared from selected rocks, cones and building types. Collision radius is approximate. To add a ramp define x, z_start, z_end, width, height, y_base. A loop defines x, z, radius, width, y_base, min_kmh. Keep approach centerline straight and level. Create a route with start, goal, radius, splits and optional yaw; `free=True` disables finish timing/records (elapsed drive time still appears).

### Historical shared stunt and scenery geometry (v0.11.6)

`stunts.py` builds the ramp shell and loop ribbon once per stage; the ramp contact uses identical sampled heights, and the loop uses a continuous assisted path. `scenery.py` generates open tunnel walls/roof, grandstand steps and bridge rails/piers. The Speedway bridge is an elevated segment of the ordinary road above a carved channel: driving on it works with existing road contact. Driving underneath overlapping roads is NOT implemented. Tunnel walls have approximate circular contacts; railings and grandstand are largely scenery. Durmitor has a revised centerline, rocks, village clusters and stronger evergreen contrast. Painter layers may still cause occlusion errors.

Future: true overlapping deck selection, movable objects, scene-level depth ordering and data-driven track editor.

### Scenic stage and loop (0.9.9)

![Historical v0.9.9 canyon centerline and loop paths](docs/scenic_preview.png)

In v0.9.9, Morača used a 3.68 km, 10.8 m wide authored road and 22 ordered directional gates. The river corridor is carved from the cached terrain, and the bridge is an ordinary road deck 25.2 m above the river terrain at its midpoint. Two open-ended tunnels have approximate wall contacts. Rails/houses are largely decorative. Durmitor uses native snow plus selected wet-asphalt segments. The coastal shoreline is authored as a piecewise-linear boundary. These are fictionalized locations, not GIS replicas. The loop uses a left entry stripe, a lateral transition from left to right above the road, a right exit stripe and a low repeat branch chosen at 270 degrees; the same path generates the visible ribbon and vehicle trajectory. Shared painter sorting is limited to landmark polygons.

### 0.10.0 competitive routes and scenery clearance

The seven single-road main routes use forward directional gates, including previously proximity-only stages. Speedway and Proving Ground support 1/3/5 laps; other main stages are point-to-point. Stunt Park and alternate routes remain solo. At load time, passive building, tree and rock footprints (conservative bounding circles) are checked against every road segment, including secondary roads, using a 1.5 m margin. Interfering props are removed before terrain grounding and collision list generation. Three Durmitor chalets are among the removed objects; intentionally placed cones, markers, gates, tunnels, bridges and rails are excluded from this audit.

![Road clearance and bridge concept](docs/images/diagrams/road_clearance_bridge.svg)

*Conceptual depiction of implemented scenery-footprint rejection and fitted bridge structure.*

### 0.10.1 finish and structures

Competitive main routes have visible checkered start/finish stripes. Later directional gates remain recognizable after a missed gate; skipped gates invalidate the record. A forward finish crossing after sufficient signed course progress can end an unranked lap, even if gates or mandatory stunts were missed. Alternate routes retain their prior proximity rules. Both authored bridge decks are fitted to the actual cached main-road edges, with opaque road tops, closed undersides, side rails and approximate rail contact; no overlapping road-layer system yet. Wrong-lane approach through a loop entrance plane rebounds the player, while the valid guided right exit is unobstructed.

### Atmospheric styling (0.10.2)

Durmitor and Morača use restrained distance-based color blending in Solid mode, starting at 95 m and saturating at 355 m. This affects selected landscape/road primitives, not all scene geometry. No track layout, road grip, collision or checkpoint changes. Retro Wire/Debug Mesh keep their existing colors.

### 0.10.3 scope

No road, scenery, checkpoint, stunt or terrain changes. Cockpit changes are display-only and preserve the existing stage and record compatibility.

**0.10.4:** renderer-only maintenance; no changes to track geometry or race rules.

### Track families and next steps

The design goal is a change of rhythm, not simply a larger map. Keep current stages playable while developing alternatives; changed courses must receive a new record/ghost namespace or route ID.

| Track family | Driving character | Primary success criterion |
|---|---|---|
| Rally | Alternating fast sectors and technical bends | Clean, readable time trial / race |
| Stunts | Speed, ramps, loops and replay | Fun, clear approach and landing |
| 4×4 Trail | Low range, precise low-speed line selection | Complete obstacles and recover safely |

#### Durmitor and Morača — historical design brief (v0.10.5)

![Baseline elevation profiles and future direction](docs/images/concepts/mountain_rally_baseline.svg)

*The curves above are computed from v0.10.5 main-road X/Y/Z points and horizontal arc length, not surveyed geography. This is the historical baseline; the initial changes are implemented in v0.10.6 below.*

- **Durmitor:** retain snow/wet asphalt contrast; introduce distinct climbs, crests, short downhill braking zones, a few tighter hairpins and generous recovery shoulders. Make icy sectors readable before entry. Keep chalets and trees outside the clearance envelope.
- **Morača:** use stronger local changes of grade, cliff-side switchbacks and open fast river sectors. Keep tunnel portals, bridge decks and their approaches aligned with road geometry; avoid a sharp curve immediately at a tunnel exit. Use guardrails and sight cues rather than an invisible barrier.
- First compare revised elevation and curvature against the current baseline. Then drive each stage in both directions only where routes support it, check checkpoint order, grade/grip combinations, AI completion, bridge fit, clearance and replay views. Tune pace before increasing difficulty further.

#### 4×4 Extreme Trail (working title)

![Technical trail concept](docs/images/concepts/extreme_trail.svg)

*Concept section, not to scale; no playable new trail or water physics in this release.*

A compact point-to-point course emphasizing first/second gear and low range rather than top speed. Distinct obstacles: shallow-to-deeper ford with visible entry/exit, mud ruts, rock steps, steep climb, side-slope and controlled descent. Prototype as a solo challenge without mandatory racing, boost or new control keys. Prefer existing L/D controls where applicable; keep steering and brake simple. A safe checkpoint restart should avoid an unrecoverable stuck state. No mandatory vehicle destruction.

Proposed initial design values (not specifications or implemented settings): a 0.6–1.2 km trail, normal target 5–20 km/h, short 20–30% climbs, optional harder alternate line. Depth thresholds, traction, drag, slope and recovery must be tuned for the gameplay vehicles (especially Niva, Samurai, Defender, Panda and Duster), not based on presumed real-world wading limits. Existing Proving Ground remains available as a faster mixed training circuit.

Implementation order: (1) offline centerline/elevation/clearance test, (2) single playable road/terrain corridor with existing physics, (3) shallow water region and low-speed resistance prototype, (4) visual water/mud feedback and recovery, (5) local test in both detail levels and all render modes. No fluid simulation, full suspension articulation or multiple road levels required for the first pass.

### 0.10.6 — implemented mountain redesign

![Before/after plan and elevation](docs/images/diagrams/mountain_redesign.svg)

| Metric | Durmitor old → new | Morača old → new |
|---|---|---|
| Horizontal length | 1.77 → 1.60 km | 3.68 → 3.53 km |
| Elevation range | 102 → 150 m | 40 → 125 m |
| Max uphill grade | 11.4 → 27.9% | 3.3 → 25.8% |
| Steepest downhill | none → −16.8% | −0.7 → −28.4% |
| Directional checkpoints | 13 (new) | 22 (new) |

Durmitor retains the wet/snow sectors and introduces closer switchbacks, downhill braking and more pronounced summit climbs. Morača retains the two flat tunnel corridors and the river bridge, with steeper sections before and after the crossing, and tighter bends on the east bank. The bridge midpoint remains 25.2 m above the underlying terrain. Five passive Durmitor props and one rail are rejected by clearance checks; two canyon rails are rejected. The other stages retain their previous road coordinates. New medal targets are provisional; AI completion tests are not a human difficulty benchmark. The maps and plots are sampled from the actual source, not real-world geography or screenshots. The previous geometry is archived as `docs/data/mountain_v0_10_5.json`. Old records remain on disk; only the revised routes use the `0106` namespace. No new technical trail/water behavior in this release.


### 0.10.7 — implemented technical trail

![Route and elevation profile](docs/images/diagrams/trail_geometry.svg)

The original concept above is historical. The authored route is 831 m to the finish, 6.4 m wide, nine directional gates, with a maximum sampled climb of 31.9%, maximum descent 18.2%, crossfall up to 11.5°, a 60 m ford with a 0.65 m deep central bed, two mud sectors, and four deliberate slalom rocks. No AI, boost or surface override; all seven vehicles selectable, capable 4WDs default to low range. Recovery is by reversing or restarting. The actual playable corridor and collision envelopes need human acceptance; the ideal centerline drivetrain tests do not validate navigation around obstacles. No optional alternate line, independent suspension, fluid dynamics, true recovery winch, or separate rock-crawling axle model in this prototype.

### 0.10.8 rendering maintenance

All nine stage definitions, route revisions, checkpoint positions, surface assignments, terrain heights and scenery placements remain unchanged. Render-only road bounds and cached cell colors reduce processing. Complex landmarks retain existing rendering behavior. No new route or gameplay added.

### 0.10.9 rendering maintenance

All nine track definitions remain unchanged. The load-time deck cache retains the existing bank and ford formulas, and road sorting now uses camera depth. Verify overlapping slopes, tunnel portals, bridge approaches, ford edges and steep bends in real SDL playback before further content changes.

### v0.11.1 — Racing Intelligence & Spatial Audio

No stage geometry changes. Next: cinematic TV replay, shot selection and local screenshot capture (v0.11.2). Hardware controller support and multiplayer remain deferred until hardware testing.

### v0.11.2 — Cinematic Replay & Racing Atmosphere

No stage geometry changes. Next: local acceptance of audio, AI and broadcast, then selective visual polish. Gamepad/wheel and split-screen remain deferred pending hardware and CPU budget validation.

### v0.11.3 — Selective roadside readability

Two new advisory turn boards on Durmitor and four on Morača. Signs are chosen from the tighter sampled bends, placed ahead of the bend outside the complete road corridor, rejected if existing scenery or excessive terrain steps interfere, and spaced along the route. A board is deliberately non-colliding and rendered only from its approach side within 140 m. There is no change to the authored road, route gates, surface mix, ramp/loop, bridge or collision geometry. Existing route revisions and records remain valid. Actual sign visibility from the cockpit requires local acceptance.

![Stage artwork and actual route maps](docs/images/previews/menu_landscapes.png)

The menu provides an overview of all roads, including alternate routes in the Stunt Park. Green = main route start; white = main route finish. The route thumbnail is an overview, not navigation guidance during a race.

### Next content pass — player feedback (planned, not implemented)

| Area | Design proposal | Acceptance |
|---|---|---|
| Speedway | Add a second jump sector, a smaller rhythm ramp and a second loop where route geometry allows; preserve recovery distance and alternate fast straights with stunts | AI paths, direction gates, approach speed, landing visibility, lap timing, 1% low |
| Rally stages | Alternate flowing sections with sharper turns, scenic landmarks and optional small crests; avoid repeating the same bend profile | No scenery intrusion or blind impassable crests; preserve route identity |
| 4×4 Extreme Trail | Keep water, mud, rock slalom and climbs technical; increase pace on easier connecting sections (e.g. 25–35 km/h target, pending tuning) | All suitable 4WD vehicles complete; no mandatory high-speed entry into water |
| Elevation rendering | v0.11.4 adds top-face rejection and camera clearance; investigate any remaining road/terrain occlusion with screenshots | All camera modes, mountain crests, bridge and loop regression |

Changed driveable geometry or trial speed rules require new record namespaces and ghost compatibility checks. Prefer a few memorable sectors over a large number of repetitive obstacles. No changes to route geometry or rules in v0.11.4.

### v0.11.5 — Static audit and next design gates

No road points, stunt counts, route gates, or trial pacing changed. [Static audit JSON](docs/data/world_audit_v0_11_5.json) and [audit script](tools/track_audit.py) provide a reproducible baseline. Mountain shoulder ribbons and road coverage are presentation changes; ordinary road/terrain discrepancies remain measured. New box collider footprints pass the passive scenery clearance rule.

![Speedway / arena plan](docs/images/concepts/stunt_track_expansion.svg)

See [Level design](LEVEL_DESIGN.md) for the next Speedway, park and trail changes and the six rally location redesign concepts. Each changed route receives a new revision when implemented.

### v0.11.7 — Rally stages I

![Historical Rallycross and Skadar routes and elevations (retired coastal panel omitted)](docs/images/diagrams/rally_redesign_0117.svg)

| Stage | Length | Width | Gates | Ramp heights | Main route |
|---|---:|---:|---:|---|---|
| Rallycross Proving Ground | 1,106 m | 12 m | 9 | 1.15 m | Circuit, plus solo sprint |
| Skadar Gravel Rally II | 1,633 m | 10.5 m | 14 | 1.10 / 0.95 m | Point-to-point |
| Adriatic Rally II | 2,657 m | 11 m | 23 | None | Point-to-point |

All ramp approaches align with a straight, level underlying road. Sampled landings extend 35 m past each lip. Gravel material changes ramp deck color, not its contact model. Coast uses the existing mountain presentation rules; road and shoulders are sampled outside the authored water boundaries. Skadar has a dry raised connector and lake scenery, not a new bridge. Medal times are preliminary (50/65/85, 66/84/108 and 95/120/150 s respectively). Only the three changed locations use `0117`. The new polygon sprint has directional gates. Archived [before](docs/data/rally_0116.json) and [after](docs/data/rally_0117.json) data include route, surface, water and ramp definitions.


### v0.11.8 — Mountain rally II

![Mountain route and elevation comparison](docs/images/diagrams/mountain_refinement_0118.svg)

| Stage | Length | Elevation range | Grade min / max | Main change |
|---|---:|---:|---:|---|
| Durmitor | 1,601 m | 150 m | -16.79% / 27.94% | Flat 120 m initial approach, 0.85 m crest ramp at Z 55–79 m; snow and wet asphalt |
| Lovcen | 1,561 m | 170 m | -3.81% / 26.69% | 9.6 m road, short mid-stage descent and scenic sector contrast |
| Moraca | 3,531 m | 125 m | -28.42% / 25.81% | Same bridge/tunnels/centerline; wet climb and gravel ridge |

All nine stages are retained. Archive [0117 geometry](docs/data/mountains_0117.json) and [0118 geometry](docs/data/mountains_0118.json). Three new record namespaces. The central crest landing is sampled to 35 m beyond the ramp; no promise for arbitrary speed or line.

![Actual clipped Lovcen road corridor](docs/images/diagrams/mountain_corridor_0118.svg)

### v0.11.9 — Geometry freeze

All existing stage layouts and authored objects retain their v0.11.8 geometry and route revision keys. The mountain renderer reuses the same cut cells and bank ribbons; no new scenery, ramps or track length adjustments. See [World integrity](WORLD_INTEGRITY.md) for presentation-only changes.
